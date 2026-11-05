"""Plot only already accepted live points, explicitly not a sealed result."""
import argparse
from decimal import Decimal
import json
import os
from pathlib import Path


def plot(snapshot,destination):
    snapshot,destination=Path(snapshot).resolve(),Path(destination).resolve()
    value=json.loads(snapshot.read_text(encoding='utf-8-sig'))
    destination.mkdir(parents=True,exist_ok=False)
    os.environ['MPLCONFIGDIR']=str(destination.parent/'matplotlib_progress_cache')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    budget=value['metadata']['clock']['budget_s']
    elapsed=min(value['elapsed_s'],budget)
    rows=sorted((row for row in value['trials'] if row.get('disposition')=='ELIGIBLE'
        and row.get('accepted_elapsed_s') is not None and row['accepted_elapsed_s']<=elapsed),
        key=lambda row:row['accepted_elapsed_s'])
    baseline=next(row for row in rows if row['trial_id']=='trial_0001')
    a0=Decimal(baseline['area_decimal']);best=None;curve=[]
    for row in rows:
        area=Decimal(row['area_decimal'])
        if best is None or area<best:
            best=area
            curve.append((row['accepted_elapsed_s']/60,float(100*(a0-area)/a0),row['trial_id']))
    fig,axis=plt.subplots(figsize=(9,4.8))
    x=[row[0] for row in curve];y=[row[1] for row in curve]
    axis.axvspan(0,baseline['accepted_elapsed_s']/60,color='#eeeeee',label='Before accepted baseline')
    axis.axhline(3,color='#b46936',ls='--',lw=1.2,label='Strict target: greater than 3%')
    axis.step(x+[elapsed/60],y+[y[-1]],where='post',color='#155d77',lw=2)
    axis.scatter(x,y,color='#155d77',s=28)
    for instant,gain,name in curve[1:]:
        at_right=instant>.85*elapsed/60
        axis.annotate(f'{name}\n{gain:.4f}%',(instant,gain),xytext=(-8 if at_right else 6,10 if at_right else -6),
            ha='right' if at_right else 'left',va='bottom' if at_right else 'top',textcoords='offset points',fontsize=8,
            bbox={'facecolor':'white','edgecolor':'none','alpha':.9,'pad':1.5})
    axis.set(xlim=(0,max(1,elapsed/60)),ylim=(-.2,max(4.3,max(y)+.6)),xlabel='Elapsed from original start (min)',
        ylabel='Verified mapped-cell area improvement (%)',
        title='Live accepted results — eight-hour main is still running')
    axis.legend(loc='lower right',fontsize=8)
    axis.grid(alpha=.2)
    fig.text(.12,.015,f'{len(rows)} eligible trials; observed through {elapsed/3600:.2f} h of 8 h. Fresh confirmation and physical results pending.',fontsize=8)
    fig.tight_layout(rect=(0,.045,1,1))
    for suffix in ('png','svg'):
        fig.savefig(destination/('accepted_progress.'+suffix),dpi=180)
    plt.close(fig)
    (destination/'scope.json').write_text(json.dumps({'scope':'LIVE_UNSEALED_PROGRESS_ONLY','snapshot':str(snapshot),
        'elapsed_s':elapsed,'budget_s':budget,'eligible_trials':len(rows),'current_gain_percent':str(100*(a0-best)/a0)},indent=2)+'\n')
    return str(destination/'accepted_progress.png')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--snapshot',required=True);parser.add_argument('--out',required=True)
    args=parser.parse_args();print(plot(args.snapshot,args.out))
