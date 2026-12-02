"""Offline research plots for the civilian UAV corridor simulation.

Accepts SimulationResult or its exported run.json. No simulation or optimization
is run by the plotting functions. Figures are returned for customization; save_all
writes independent figures and closes them. Missing estimates remain missing.

CLI: python visualization.py results/experiment_01/run.json --output figures
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from collections import defaultdict

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Circle, Rectangle, Ellipse
from matplotlib.lines import Line2D


class Visualizer:
    """Plot a completed or partial run, without changing any simulation state."""

    def __init__(self, result):
        if isinstance(result, (str, Path)):
            path = Path(result)
            if path.is_dir():
                path = path / 'run.json'
            with path.open(encoding='utf-8') as f:
                data = json.load(f)
        else:
            from simulation import SimulationResult
            if not isinstance(result, SimulationResult):
                raise TypeError('Expected SimulationResult or path to run.json.')
            data = dict(config=result.config.as_dict(), steps=[asdict(s) for s in result.steps],
                        uav_records=[asdict(r) for r in result.uav_records],
                        lifecycles=[asdict(r) for r in result.lifecycles])
        self.config = data['config']
        self.steps = sorted(data['steps'], key=lambda s: s['slot'])
        self.rows = sorted(data['uav_records'], key=lambda r: r['slot'])
        self.lifecycles = data['lifecycles']
        self.dt = float(self.config['radar']['T0'])
        self.by_id = defaultdict(list)
        self.by_slot = defaultdict(list)
        self.step_by_slot = {s['slot']: s for s in self.steps}
        for r in self.rows:
            self.by_id[r['uav_id']].append(r)
            self.by_slot[r['slot']].append(r)
        self.ids = list(dict.fromkeys([r['uav_id'] for r in self.lifecycles] + list(self.by_id)))
        self.time = np.array([s['time'] for s in self.steps])
        self.colors = {uid: plt.get_cmap('tab20')(i % 20) for i, uid in enumerate(self.ids)}

    @classmethod
    def from_json(cls, path):
        return cls(path)

    @staticmethod
    def _figure(title, xlabel='Simulation time (s)', ylabel=None, figsize=(8, 4.5)):
        fig, ax = plt.subplots(figsize=figsize, layout='constrained')
        ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
        ax.grid(alpha=.22)
        return fig, ax

    @staticmethod
    def _empty(ax, message='No recorded samples'):
        ax.text(.5, .5, message, transform=ax.transAxes, ha='center', va='center')

    @staticmethod
    def _legend(ax, **kwargs):
        handles, labels = ax.get_legend_handles_labels()
        if handles:
            ax.legend(**kwargs)

    def _values(self, key):
        return np.array([np.nan if s[key] is None else s[key] for s in self.steps], dtype=float)

    def _slot(self, slot):
        if not self.steps:
            raise ValueError('No completed revisits available.')
        if slot is None:
            return self.steps[-1]
        if slot not in self.step_by_slot:
            raise ValueError(f'Revisit {slot} is not recorded.')
        return self.step_by_slot[slot]

    def _geometry(self, ax):
        cfg = self.config['corridor']
        (xmin, xmax), (ymin, ymax) = [sorted(p) for p in cfg['coordinates']]
        xr, yr = cfg['radar_x'], cfg['radar_y']
        rect = Rectangle((xmin, ymin), xmax-xmin, ymax-ymin, fill=False,
                         linewidth=1.5, edgecolor='0.3', label='Corridor', zorder=3)
        ax.add_patch(rect)
        ax.scatter([xr], [yr], marker='^', s=65, color='black', label='Radar', zorder=5)
        # Geometry sets the minimum view; plotted estimates may enlarge it.
        ax.update_datalim([(xmin, ymin), (xmax, ymax), (xr, yr)])
        ax.autoscale_view()
        ax.set_aspect('equal', adjustable='box')
        return rect, (xr, yr)

    def plot_trajectories(self, uav_ids=None):
        fig, ax = self._figure('UAV trajectories', 'x (m)', 'y (m)', (9, 5.5))
        self._geometry(ax)
        ids = self.ids if uav_ids is None else list(uav_ids)
        for uid in ids:
            rows = self.by_id.get(uid, [])
            if not rows:
                continue
            true = np.asarray([r['true_state'][:2] for r in rows])
            est = np.asarray([r['estimated_state'][:2] if r['estimated_state'] is not None else [np.nan]*2 for r in rows])
            color = self.colors[uid]
            ax.plot(*true.T, color=color, lw=1.5, marker='.', ms=3, label=f'UAV {uid}')
            ax.plot(*est.T, color=color, ls='--', marker='x', ms=3, lw=1.2)
        handles, labels = ax.get_legend_handles_labels()
        if len(ids) <= 12:
            handles += [Line2D([], [], color='0.3', ls='-', label='True'),
                        Line2D([], [], color='0.3', ls='--', label='Estimated')]
            ax.legend(handles=handles, fontsize=8, ncol=2)
        else:
            ax.legend(handles=handles[:2]+[Line2D([], [], color='0.3', ls='-', label='True'),
                        Line2D([], [], color='0.3', ls='--', label='Estimated')], fontsize=8)
        if not self.rows: self._empty(ax, 'No active UAV samples')
        return fig

    @staticmethod
    def covariance_ellipse(mean, covariance, confidence=.95, **kwargs):
        """2D Gaussian confidence ellipse, in physical x/y coordinates."""
        if not 0 < confidence < 1:
            raise ValueError('confidence must be in (0, 1).')
        mean = np.asarray(mean, dtype=float)
        P = np.asarray(covariance, dtype=float)
        if mean.shape != (2,) or P.shape != (2, 2) or not np.all(np.isfinite(P)) or not np.all(np.isfinite(mean)):
            raise ValueError('Expected finite 2D mean and 2x2 covariance.')
        if not np.allclose(P, P.T, rtol=1e-9, atol=1e-12):
            raise ValueError('Covariance must be symmetric.')
        vals, vecs = np.linalg.eigh((P+P.T)/2)
        if vals.min() < -1e-10*max(1., np.abs(vals).max()):
            raise ValueError('Covariance is not positive semidefinite.')
        vals = np.maximum(vals, 0.)
        radius = np.sqrt(-2*np.log1p(-confidence))  # chi-square(2) quantile
        direction = vecs[:, 1]
        return Ellipse(mean, 2*radius*np.sqrt(vals[1]), 2*radius*np.sqrt(vals[0]),
                       angle=np.degrees(np.arctan2(direction[1], direction[0])), **kwargs)

    def plot_snapshot(self, slot=None, confidence=.95, *, zoom_corridor=False):
        if not 0 < confidence < 1: raise ValueError('confidence must be in (0, 1).')
        s = self._slot(slot)
        fig, ax = self._figure(f"Revisit {s['slot']} | t = {s['time']:g} s | coverage = {s['coverage']:.1%}", 'x (m)', 'y (m)', (9, 5.5))
        rect, radar = self._geometry(ax)
        # Clip to rectangle; the disk is not the actual surveillance region.
        if s['max_range'] > 0:
            disk = Circle(radar, s['max_range'], facecolor='tab:green', alpha=.17, edgecolor='none', label='Detectable corridor area', zorder=1)
            # add_artist avoids scaling axes to very large detection disks.
            ax.add_artist(disk)
            disk.set_clip_path(rect)  # set after adding; axes may assign a default clip
        styles = {'selected': 'o', 'deferred': 's', 'discovered': 'D', 'undetected': 'x'}
        used = set()
        for r in self.by_slot[s['slot']]:
            uid = r['uav_id']; color = self.colors[uid]; status = r['status']
            x, y = r['true_state'][:2]
            ax.scatter(x, y, color=color, marker=styles[status], s=36, zorder=5,
                       label=status.title()+' (true)' if status not in used else '_nolegend_')
            used.add(status)
            ax.annotate(str(uid), (x,y), xytext=(4,5), textcoords='offset points', fontsize=8)
            if r['estimated_state'] is not None:
                ex, ey = r['estimated_state'][:2]
                ax.scatter(ex, ey, marker='+', color='black', s=45, linewidths=1., zorder=6)
                ax.plot([x,ex],[y,ey],color=color,alpha=.55,lw=.8)
                if r['covariance'] is not None:
                    ellipse = self.covariance_ellipse((ex,ey), np.asarray(r['covariance'])[:2,:2], confidence,
                                                      facecolor='none', edgecolor=color, lw=1.2, zorder=4)
                    ax.add_patch(ellipse)
        if zoom_corridor:
            x,y = rect.get_xy(); w,h = rect.get_width(),rect.get_height()
            pad = max(.05*h, 1.)
            ax.set(xlim=(x-.02*w,x+1.02*w), ylim=(y-pad,y+h+pad))
        else:
            ax.autoscale_view()
        handles, labels = ax.get_legend_handles_labels()
        handles += [Line2D([], [], color='0.3', marker='+', ls='none', label='Estimate'),
                    Line2D([], [], color='0.3', label=f'{confidence:.0%} covariance ellipse')]
        ax.legend(handles=handles, fontsize=8, loc='best', ncol=2)
        return fig

    def plot_rmse(self):
        fig, ax = self._figure('Position estimation accuracy', ylabel='Position RMS (m)')
        rms = self._values('position_rmse')
        # Same population as the recorded RMSE (all available estimates).
        predicted = []
        existing = []
        for s in self.steps:
            rows = self.by_slot[s['slot']]
            costs = [r['posterior_cost'] for r in rows if r['position_error'] is not None and r['posterior_cost'] is not None]
            errors = [r['position_error'] for r in rows if r['status'] in ('selected','deferred') and r['position_error'] is not None]
            predicted.append(np.sqrt(np.mean(costs)) if costs else np.nan)
            existing.append(np.sqrt(np.mean(np.square(errors))) if errors else np.nan)
        ax.plot(self.time, rms, 'o-', label='Actual RMSE (all estimates)', ms=3)
        ax.plot(self.time, predicted, '--', label='Predicted RMS uncertainty')
        ax.plot(self.time, existing, ':', label='Actual RMSE (existing tracks)')
        if not np.any(np.isfinite(rms)): self._empty(ax, 'No estimated UAV positions')
        ax.set_ylim(bottom=0); self._legend(ax)
        return fig

    def plot_tracking_cost(self):
        fig, ax = self._figure('Weighted tracking cost (pre-scan tracks)', ylabel='Weighted position variance (m²)')
        ax.plot(self.time, self._values('tracking_cost'), 'o-', ms=3, label='All existing tracks')
        deferred = [sum(r['weight']*r['posterior_cost'] for r in self.by_slot[s['slot']] if r['status']=='deferred') for s in self.steps]
        ax.plot(self.time, deferred, '--', label='Deferred-track contribution')
        if not self.steps: self._empty(ax)
        ax.set_ylim(bottom=0); self._legend(ax)
        return fig

    def plot_coverage(self):
        fig, ax = self._figure('Modeled scanning coverage', ylabel='Corridor coverage (%)')
        ax.plot(self.time, 100*self._values('coverage'), 'o-', ms=3, label='Detectable area fraction')
        ax.set_ylim(0,105)
        if not self.steps: self._empty(ax)
        self._legend(ax); return fig

    def plot_population(self):
        fig, ax = self._figure('UAV population and tracking service', ylabel='Number of UAVs')
        for key, label in [('active_count','Active'),('tracked_count','Known after scanning'),('undetected_count','Undetected')]:
            ax.step(self.time, self._values(key), where='post', label=label)
        for key, label in [('selected_ids','Selected'),('deferred_ids','Deferred'),('detected_ids','New discoveries')]:
            ax.plot(self.time, [len(s[key]) for s in self.steps], marker='.', ls='--', label=label)
        ax.set_ylim(bottom=0); self._legend(ax, ncol=2)
        if not self.steps: self._empty(ax)
        return fig

    def _stacked(self, title, ylabel, keys, labels, limit, limit_label, tracking_limit=None):
        fig, ax = self._figure(title, ylabel=ylabel)
        a,b = (self._values(k) for k in keys)
        ax.bar(self.time,a,width=.8*self.dt,label=labels[0])
        ax.bar(self.time,b,bottom=a,width=.8*self.dt,label=labels[1])
        ax.axhline(limit,color='0.25',ls='--',label=limit_label)
        if tracking_limit is not None and tracking_limit < limit:
            ax.axhline(tracking_limit,color='0.45',ls=':',label='Maximum tracking time')
        ax.set_ylim(bottom=0); self._legend(ax)
        if not self.steps: self._empty(ax)
        return fig

    def plot_time_allocation(self):
        return self._stacked('Revisit time allocation','Time (s)',('tracking_time','scan_time'),('Tracking','Scanning'),self.dt,'Revisit budget',min(self.dt*self.config['objective']['theta_max'], self.dt-self.config['objective']['scan_time_min']))

    def plot_energy_allocation(self):
        return self._stacked('Transmission energy per revisit','Energy (J)',('tracking_energy','scan_energy'),('Tracking','Scanning'),self.config['objective']['energy_max'],'Energy budget')

    def _resource_heatmap(self, field, title, unit, convert=None):
        fig, ax = self._figure(title, 'Revisit index', 'Task', (9, max(3.8, min(12, 2+.32*(len(self.ids)+1)))))
        if not self.steps: self._empty(ax); return fig
        data = np.full((len(self.ids)+1,len(self.steps)),np.nan)
        id_index = {uid:i for i,uid in enumerate(self.ids)}
        slot_index = {s['slot']:i for i,s in enumerate(self.steps)}
        for r in self.rows:
            if r['status']=='selected':
                data[id_index[r['uav_id']],slot_index[r['slot']]] = r[field]
        scan_key = 'scan_time' if field=='dwell_time' else 'scan_power'
        data[-1] = [s[scan_key] if s['scan_time']>0 else (0 if field=='dwell_time' else np.nan) for s in self.steps]
        if convert is not None: data = convert(data)
        cmap = plt.get_cmap('viridis').copy(); cmap.set_bad('0.90')
        im = ax.imshow(np.ma.masked_invalid(data),aspect='auto',interpolation='none',cmap=cmap)
        fig.colorbar(im,ax=ax,label=unit)
        self._heatmap_ticks(ax, self.ids, scan=True)
        ax.grid(False)
        return fig

    def _heatmap_ticks(self, ax, ids, scan=False):
        indices = np.unique(np.linspace(0,len(self.steps)-1,min(len(self.steps),10),dtype=int))
        ax.set_xticks(indices, [str(self.steps[i]['slot']) for i in indices])
        labels = [f'UAV {uid}' for uid in ids]+(['Scan'] if scan else [])
        ax.set_yticks(np.arange(len(labels)),labels,fontsize=8)

    def plot_dwell_times(self):
        return self._resource_heatmap('dwell_time','Task dwell times (scan = total; gray = not scheduled)','Seconds')

    def plot_transmission_power(self):
        def dbm(x):
            with np.errstate(divide='ignore',invalid='ignore'):
                return np.where(x>0,10*np.log10(x)+30,np.nan)
        return self._resource_heatmap('power','Individual transmission power (gray = not transmitting)','dBm',dbm)

    def plot_scheduling(self):
        fig, ax = self._figure('Tracking task scheduling', 'Revisit index', 'UAV', (9,max(3.5,min(12,2+.32*len(self.ids)))))
        if not self.steps or not self.ids: self._empty(ax,'No UAV scheduling records'); return fig
        states = ['Absent','Undetected','Discovered','Deferred','Selected']
        colors = ['#f4f4f4','#a6a6a6','#4c78a8','#f2b447','#39936b']
        data=np.zeros((len(self.ids),len(self.steps)),dtype=int)
        ids={uid:i for i,uid in enumerate(self.ids)}; slots={s['slot']:i for i,s in enumerate(self.steps)}
        for r in self.rows: data[ids[r['uav_id']],slots[r['slot']]]=states.index(r['status'].title())
        im=ax.imshow(data,aspect='auto',interpolation='nearest',cmap=ListedColormap(colors),norm=BoundaryNorm(np.arange(-.5,5.5),5))
        cb=fig.colorbar(im,ax=ax,ticks=range(5)); cb.ax.set_yticklabels(states)
        self._heatmap_ticks(ax,self.ids); ax.grid(False)
        return fig

    def plot_convergence(self, slot=None):
        s=self._slot(slot); h=s['history']
        fig, ax=self._figure(f"Incumbent utility improvement | revisit {s['slot']}",'Cumulative objective evaluations','Utility gain from initial allocation')
        if not h: self._empty(ax,'No optimization history'); return fig
        # Avoid subtracting two large utilities near beta by using components.
        beta=self.config['objective']['beta']; ref=h[0]
        gains=[beta*(r['coverage']-ref['coverage'])-(r['tracking_cost']-ref['tracking_cost']) for r in h]
        evaluations=np.array([r['evaluations'] for r in h])
        ax.plot(evaluations,gains,'o-',ms=4)
        if len(h)<=16:
            for x,y,r in zip(evaluations,gains,h):
                ax.annotate(f"{r['block']} {r['iteration']}",(x,y),xytext=(3,5),textcoords='offset points',fontsize=7)
        return fig

    def plot_runtime(self):
        fig, ax=self._figure('Computation time per revisit',ylabel='Wall-clock time (s)')
        ax.plot(self.time,self._values('optimizer_seconds'),'o-',ms=3,label='Optimizer')
        ax.plot(self.time,self._values('step_seconds'),'--',label='Complete step')
        ax.axhline(self.dt,color='0.25',ls=':',label='Revisit interval (reference)')
        ax.set_ylim(bottom=0); self._legend(ax)
        if not self.steps: self._empty(ax)
        return fig

    def save_all(self, directory, *, slot=None, dpi=300, file_format='png'):
        """Save all plots; skip snapshot/convergence if no completed revisits."""
        if file_format not in ('png','svg'): raise ValueError('file_format must be png or svg.')
        if not isinstance(dpi,int) or dpi<=0: raise ValueError('dpi must be a positive integer.')
        if slot is not None: self._slot(slot)
        folder=Path(directory); folder.mkdir(parents=True,exist_ok=True)
        jobs=[('trajectories',self.plot_trajectories),('rmse',self.plot_rmse),('tracking_cost',self.plot_tracking_cost),
              ('coverage',self.plot_coverage),('population',self.plot_population),('time_allocation',self.plot_time_allocation),
              ('energy_allocation',self.plot_energy_allocation),('dwell_times',self.plot_dwell_times),
              ('transmission_power',self.plot_transmission_power),('scheduling',self.plot_scheduling),('runtime',self.plot_runtime)]
        if self.steps:
            jobs += [('snapshot',lambda:self.plot_snapshot(slot)),('convergence',lambda:self.plot_convergence(slot))]
        paths=[]
        for name,fn in jobs:
            fig=fn()
            try:
                path=folder/f'{name}.{file_format}'; fig.savefig(path,dpi=dpi,bbox_inches='tight'); paths.append(path)
            finally: plt.close(fig)
        return paths


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', help='Export directory or run.json')
    parser.add_argument('--output',default='figures')
    parser.add_argument('--slot',type=int,default=None,help='Revisit for snapshot and convergence (default: last)')
    parser.add_argument('--format',choices=['png','svg'],default='png')
    parser.add_argument('--dpi',type=int,default=300)
    args=parser.parse_args()
    plt.switch_backend('Agg')
    paths=Visualizer.from_json(args.run).save_all(args.output,slot=args.slot,dpi=args.dpi,file_format=args.format)
    for path in paths: print(path)


if __name__=='__main__': 
    main()