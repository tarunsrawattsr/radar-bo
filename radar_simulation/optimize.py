"""Feasible alternating Bayesian optimization for the UAV corridor simulation.

Dependencies: numpy, scipy, scikit-learn. All physical powers in W, time in s.
The caller owns the scheduling/EKF lifecycle. This module only evaluates a
frozen Objective, never advances traffic or consumes radar/scanner randomness.
"""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter
import numpy as np
from scipy.special import ndtr
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern
from threadpoolctl import threadpool_limits
from objective import Allocation, Objective, ObjectiveResult, InfeasibleAllocationError


@dataclass(frozen=True)
class OptimizerConfig:
    """Provisional numerical budgets, not radar parameters.

    bo_evaluations is the maximum NEW objective calls per block, including
    initial_samples. The incumbent is reused at no additional evaluation cost.
    xi is measured in standardized GP-output units. tol is relative to raw U;
    patience avoids stopping on a single unchanged alternating round.
    """
    initial_samples: int = 6
    bo_evaluations: int = 20
    candidate_pool: int = 256
    max_iterations: int = 6
    tolerance: float = 1e-9
    patience: int = 2
    xi: float = 0.01
    length_scale: float = 0.35
    nugget: float = 1e-8
    seed: int | None = 42

    def __post_init__(self):
        for name in ('initial_samples','bo_evaluations','candidate_pool','max_iterations','patience'):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, np.integer)) or v < 1:
                raise ValueError(f'{name} must be a positive integer.')
        if self.initial_samples > self.bo_evaluations:
            raise ValueError('initial_samples cannot exceed bo_evaluations.')
        for name in ('tolerance','xi','length_scale','nugget'):
            v = getattr(self,name)
            if not np.isfinite(v) or v < 0 or (name in ('length_scale','nugget') and v == 0):
                raise ValueError(f'Invalid {name}.')


@dataclass(frozen=True)
class IterationRecord:
    iteration: int
    block: str
    allocation: Allocation
    result: ObjectiveResult
    evaluations: int  # cumulative, including initial allocation


@dataclass(frozen=True)
class OptimizationResult:
    allocation: Allocation
    result: ObjectiveResult
    track_ids: tuple
    deferred_track_ids: tuple
    history: tuple[IterationRecord, ...]
    evaluations: int
    iterations: int
    stop_reason: str
    elapsed_seconds: float

    @property
    def utility(self):
        return self.result.utility


def expected_improvement(mean, std, best, xi=0.01):
    """EI for maximization, including the zero-variance limit."""
    mean, std = np.broadcast_arrays(np.asarray(mean,float),np.asarray(std,float))
    delta = mean - best - xi
    z = np.divide(delta, std, out=np.zeros_like(delta), where=std>0)
    ei = delta*ndtr(z) + std*np.exp(-0.5*z*z)/np.sqrt(2*np.pi)
    return np.maximum(0., np.where(std>0,ei,np.maximum(delta,0.)))


def _score(result, reference, beta):
    # Algebraically U - U_ref; subtract components before combining to avoid
    # losing small tracking improvements when beta*coverage is near 1e6.
    return beta*(result.scanning_performance-reference.scanning_performance) - (
        result.tracking_cost-reference.tracking_cost)


class _Block:
    """A box intersected with explicit linear inequalities in physical units."""
    def __init__(self, objective, allocation, kind):
        self.obj, self.kind, self.fixed = objective, kind, allocation
        n = objective.n_tracks
        c = objective.config
        if kind == 'dwell':
            self.x0 = np.asarray(allocation.tracking_dwells,float)
            self.lo, self.hi = np.full(n,c.tau_min),np.full(n,c.tau_max)
            p, ps = np.asarray(allocation.tracking_powers),allocation.scan_power
            self.A = np.vstack((np.ones(n),p-ps))
            self.b = np.array([objective.max_tracking_time,c.energy_max-ps*objective.T0])
        elif kind == 'power':
            tau = np.asarray(allocation.tracking_dwells,float)
            ts = max(0.,objective.T0-float(tau.sum()))
            self.x0 = np.array([*allocation.tracking_powers,allocation.scan_power])
            self.lo = np.array([*([objective.p_min]*n),objective.scan_power_min])
            self.hi = np.array([*([objective.p_max]*n),objective.scan_power_max])
            self.A = np.array([[*tau,ts]])
            self.b = np.array([c.energy_max])
        else:
            raise ValueError('Unknown block.')
        self.free = self.hi > self.lo

    def allocation(self,x):
        if self.kind == 'dwell':
            return Allocation(tuple(x),self.fixed.tracking_powers,self.fixed.scan_power)
        return Allocation(self.fixed.tracking_dwells,tuple(x[:-1]),float(x[-1]))

    def feasible(self,x):
        a = self.allocation(x)
        return self.obj.is_feasible(a.tracking_dwells,a.tracking_powers,a.scan_power)

    def encode(self,x):
        x = np.asarray(x)[...,self.free]
        lo, hi = self.lo[self.free],self.hi[self.free]
        if self.kind == 'power':
            return np.log(x/lo)/np.log(hi/lo)
        return (x-lo)/(hi-lo)

    def _segment(self,anchor,target,fraction):
        """Clip the line toward target to linear feasible halfspaces."""
        direction = target-anchor
        slope = self.A@direction
        slack = self.b-self.A@anchor
        positive = slope>0
        limit = 1.
        if np.any(positive):
            limit = min(1.,max(0.,float(np.min(slack[positive]/slope[positive]))))
        x = np.clip(anchor+fraction*limit*direction,self.lo,self.hi)
        if not self.feasible(x):  # fallback only for numerical roundoff
            x = np.clip(anchor+fraction*limit*(1-1e-9)*direction,self.lo,self.hi)
        return x if self.feasible(x) else anchor.copy()

    def pool(self,rng,best,size):
        # Diverse anchors: incumbent and minimum-power point, or a dwell point
        # which minimizes the block's linear energy expression subject to time.
        anchor = self.lo.copy()
        if self.kind == 'dwell':
            # Negative energy coefficients favor longer tracking at fixed power.
            remaining = self.obj.max_tracking_time-float(anchor.sum())
            for j in np.argsort(self.A[1]):
                if self.A[1,j]>=0 or remaining<=0: break
                step = min(remaining,self.hi[j]-anchor[j]); anchor[j]+=step; remaining-=step
        anchors = [best,self.x0]
        if self.feasible(anchor): anchors.append(anchor)
        candidates = [a.copy() for a in anchors]
        # Explicit coordinate endpoints improve exploration of tight boundaries.
        for a in anchors:
            for j in np.flatnonzero(self.free):
                for end in (self.lo[j],self.hi[j]):
                    target=a.copy(); target[j]=end
                    candidates.append(self._segment(a,target,1.))
        for i in range(size):
            a=anchors[i%len(anchors)]
            u=rng.random(len(a))
            target=(self.lo*np.exp(u*np.log(self.hi/self.lo)) if self.kind=='power'
                    else self.lo+u*(self.hi-self.lo))
            # Mix interior points with boundary points, including box corners.
            if i%5==0: target=np.where(u<.5,self.lo,self.hi)
            fraction=1. if i%3==0 else rng.uniform(.1,1.)
            candidates.append(self._segment(a,target,fraction))
        return np.asarray(candidates)


class AlternatingBayesianOptimizer:
    """Dwell-first, then power; feasible discrete acquisition search per block."""
    def __init__(self, config: OptimizerConfig | None = None):
        self.config = OptimizerConfig() if config is None else config
        self.rng = np.random.default_rng(self.config.seed)

    def _initial(self,obj):
        n = obj.n_tracks
        c=obj.config
        p = obj.scanner.radar.config.p0
        dwell = min(c.tau_max, max(c.tau_min,min(.5,obj.max_tracking_time/n))) if n else 0.
        a=Allocation((dwell,)*n,(float(np.clip(p,obj.p_min,obj.p_max)),)*n,
                     float(np.clip(p,obj.scan_power_min,obj.scan_power_max)))
        if obj.is_feasible(a.tracking_dwells,a.tracking_powers,a.scan_power): return a
        return obj.minimum_energy_allocation()

    def _run_block(self,obj,allocation,result,kind):
        c=self.config
        block=_Block(obj,allocation,kind)
        if not np.any(block.free): return allocation,result,0
        reference=result
        X=[block.encode(block.x0)]
        y=[0.]
        best_x=block.x0.copy(); best_result=result; best_score=0.
        calls=0
        for i in range(c.bo_evaluations):
            pool=block.pool(self.rng,best_x,c.candidate_pool)
            encoded=block.encode(pool)
            # Remove duplicates and any already evaluated points. Relative
            # normalization makes the same tolerance usable for watts and seconds.
            _,idx=np.unique(np.round(encoded,12),axis=0,return_index=True)
            pool,encoded=pool[idx],encoded[idx]
            distance=np.min(np.linalg.norm(encoded[:,None,:]-np.asarray(X)[None,:,:],axis=2),axis=1)
            mask=distance>1e-10
            pool,encoded,distance=pool[mask],encoded[mask],distance[mask]
            if not len(pool): break
            if i<c.initial_samples:
                j=int(np.argmax(distance))  # space-filling initial design
            else:
                values=np.asarray(y)
                scale=max(float(values.std()),1e-12)
                standardized=(values-values.mean())/scale
                gp=GaussianProcessRegressor(kernel=Matern(length_scale=c.length_scale,nu=2.5),
                        alpha=c.nugget,optimizer=None,normalize_y=False)
                gp.fit(np.asarray(X),standardized)
                mu,sigma=gp.predict(encoded,return_std=True)
                ei=expected_improvement(mu,sigma,float(standardized.max()),c.xi)
                j=int(np.argmax(ei)) if np.any(ei>0) else int(np.argmax(distance))
            x=pool[j]; a=block.allocation(x)
            r=obj.evaluate(a.tracking_dwells,a.tracking_powers,a.scan_power)
            calls+=1
            score=_score(r,reference,obj.config.beta)
            X.append(encoded[j]); y.append(score)
            if score>best_score:
                best_score=score; best_x=x.copy(); best_result=r
        return block.allocation(best_x),best_result,calls

    def optimize(self,objective: Objective,initial: Allocation | None=None):
        """Optimize a frozen objective. Optional warm start must be feasible and
        already aligned to objective.track_ids. No implicit remapping of UAV IDs.
        """
        start=perf_counter(); c=self.config
        a=self._initial(objective) if initial is None else initial
        r=objective.evaluate(a.tracking_dwells,a.tracking_powers,a.scan_power)
        # Canonical immutable tuples even if caller supplied lists.
        a=Allocation(tuple(a.tracking_dwells),tuple(a.tracking_powers),float(a.scan_power))
        calls=1; history=[IterationRecord(0,'initial',a,r,calls)]
        stagnant=0; reason='max_iterations'; completed=0
        # Prevent excessive BLAS threading on the many small GP systems.
        with threadpool_limits(limits=1):
            for k in range(1,c.max_iterations+1):
                before=r; before_calls=calls
                for block in ('dwell','power'):
                    a,r,used=self._run_block(objective,a,r,block)
                    calls+=used
                    history.append(IterationRecord(k,block,a,r,calls))
                completed=k
                gain=_score(r,before,objective.config.beta)
                if calls==before_calls:
                    reason='no_free_candidates'; break
                relative=abs(gain)/max(1.,abs(before.utility))
                stagnant=stagnant+1 if relative<=c.tolerance else 0
                if stagnant>=c.patience:
                    reason='converged'; break
        return OptimizationResult(a,r,objective.track_ids,objective.deferred_track_ids,
                                  tuple(history),calls,completed,reason,perf_counter()-start)


def optimize(objective: Objective, config: OptimizerConfig | None = None,
             initial: Allocation | None = None):
    """Convenience entry point for a single revisit (fresh seeded optimizer)."""
    return AlternatingBayesianOptimizer(config).optimize(objective,initial)


if __name__=='__main__':
    from corridor import Corridor
    from radar import Radar,RadarConfig
    from scanning import Scanner,ScanningConfig
    from ekf import EKF
    from objective import ObjectiveConfig
    radar=Radar(Corridor([(100,900),(200,240)]),RadarConfig(),seed=42)
    scanner=Scanner(radar,ScanningConfig(),seed=42)
    tracks={1:EKF(radar,[300,220,12,0],np.diag([25.,25.,4.,4.])),
            2:EKF(radar,[650,230,10,0],np.diag([25.,25.,4.,4.]))}
    for t in tracks.values(): t.predict()
    objective=Objective(scanner,tracks,ObjectiveConfig(energy_max=1.0))
    output=optimize(objective)
    print('Track IDs:',output.track_ids)
    for h in output.history:
        print(f'{h.iteration} {h.block:7} U={h.result.utility:.9f} cost={h.result.tracking_cost:.9f} coverage={h.result.scanning_performance:.6f} evals={h.evaluations}')
    print('Allocation:',output.allocation)
    print('Scan time:',output.result.constraints.scan_time,'Energy:',output.result.constraints.total_energy)
    print('Stop:',output.stop_reason,'Elapsed:',output.elapsed_seconds,'s')
