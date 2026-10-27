"""Standalone PNG/PDF renderer of already-certified reporting data.

No selection, native measurement, phase creation or budget mutation occurs here.
The same file is exported beside verified_area_data.json for clean replotting.
"""
from __future__ import annotations
import argparse
import io
import json
import math
import os
from pathlib import Path, PureWindowsPath
import re
import subprocess
import sys
import time

STEM = 'verified_area_vs_charged_time'


def windows_path(path):
    value = str(Path(path).resolve())
    if os.name == 'nt':
        return value
    match = re.fullmatch(r'/mnt/([a-zA-Z])/(.*)', value)
    if not match:
        raise ValueError('Windows plotting runtime requires a shared /mnt/<drive>/ workspace path')
    return str(PureWindowsPath(match[1].upper() + ':/' + match[2]))


def run_export(data_path, output_dir, runtime_path, *, deadline_utc, source_path=None):
    """One bounded local software process; the caller owns its phase guard."""
    runtime = json.loads(Path(runtime_path).read_text(encoding='utf-8'))
    if runtime.get('schema') != 'sha256_reporting_runtime_v1' or runtime.get('backend') != 'Agg':
        raise ValueError('The fixed standalone plotting runtime is required')
    remaining = deadline_utc - time.time()
    if remaining <= 0:
        raise ValueError('Plotting cannot begin after its existing deadline')
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    source = Path(source_path or __file__).resolve()
    if runtime.get('mode') == 'linux_project_python':
        if os.name != 'posix':
            raise ValueError('The fixed project-local plotting interpreter must run on Linux')
        executable = runtime['python_executable_linux']
        render_path = lambda path: str(Path(path).resolve())
        module = runtime['matplotlib_module_linux']
    elif runtime.get('mode') == 'existing_windows_python_via_wsl_interop':
        executable = runtime['python_executable_windows' if os.name == 'nt' else 'python_executable_wsl']
        render_path = windows_path
        module = runtime['matplotlib_module_windows']
    else:
        raise ValueError('Unconfigured standalone plotting runtime mode')
    argv = [executable, render_path(source), '--source-json', render_path(data_path),
            '--output-dir', render_path(output_dir), '--expected-python', runtime['python_version'],
            '--expected-matplotlib', runtime['matplotlib_version'],
            '--expected-matplotlib-module', module,
            '--deadline-utc', str(deadline_utc), '--dpi', str(runtime['png_dpi'])]
    environment = dict(os.environ)
    for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
        environment[name] = '1'
    environment['MPLCONFIGDIR'] = render_path(output_dir / '.matplotlib')
    started = time.time()
    completed = subprocess.run(argv, check=False, capture_output=True, text=True, env=environment,
        timeout=min(float(runtime['maximum_render_s']), remaining))
    if completed.returncode != 0:
        raise ValueError('Standalone PNG/PDF rendering failed: ' + completed.stderr.strip())
    if time.time() >= deadline_utc:
        raise ValueError('Standalone plots completed after the original deadline')
    result = json.loads((output_dir / 'plot_runtime.json').read_text(encoding='utf-8'))
    return {**result, 'argv': argv, 'elapsed_seconds': time.time()-started,
            'scope': 'local software rendering only; no native PPA or qualification'}


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def figure(data):
    """Plot the supplied certified series without inventing an initial point."""
    import matplotlib
    matplotlib.use('Agg', force=True)
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    matplotlib.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'pdf.fonttype': 42})
    result = Figure(figsize=(10, 5.6), constrained_layout=True)
    FigureCanvasAgg(result)
    axes = result.subplots()
    colors = ('#1457a6', '#ad3c27', '#208149')
    series = data['seeds']
    controls_labelled = False
    if [row['seed'] for row in series] != [11, 29, 47]:
        raise ValueError('Plot data must retain all three planned seeds in order')
    for color, row in zip(colors, series):
        points = row['timeline']
        label = 'seed ' + str(row['seed'])
        if points:
            x = [point['charged_search_s'] for point in points]
            y = [point['area'] for point in points]
            if not all(_finite(a) and 0 <= a <= 7200 and _finite(b) and b > 0 for a, b in zip(x, y)):
                raise ValueError('Nonfinite/out-of-phase certified plot point')
            end = min(7200, max(row['charged_search_s'], x[-1]))
            axes.step(x + [end], y + [y[-1]], where='post', color=color, label=label, linewidth=1.8)
            axes.scatter(x, y, color=color, s=20, zorder=3)
        else:
            axes.plot([], [], color=color, label=label + ' (no certified point)')
        controls = [c for c in row['controls'] if c['eligible'] and c['area'] is not None and c['charged_search_s'] is not None]
        if controls:
            axes.scatter([c['charged_search_s'] for c in controls], [c['area'] for c in controls],
                         marker='s', s=45, facecolors='white', edgecolors=color, zorder=4,
                         label=None if controls_labelled else 'eligible fixed controls')
            controls_labelled = True
    baseline = data.get('baseline_area')
    if baseline is not None:
        if not _finite(baseline) or baseline <= 0:
            raise ValueError('Invalid admission reference area')
        axes.axhline(baseline, color='#777777', linestyle='--', linewidth=1.2, label='admission reference median')
    if not any(row['timeline'] for row in series):
        axes.text(.5, .5, 'No certified native area observations available', ha='center', transform=axes.transAxes)
    axes.set(xlim=(0, 7200), xlabel='Charged elapsed search wall time (s), including controls and proof',
             ylabel='Area (library_area)', title='Best verified feasible mapped cell area')
    axes.grid(alpha=.25)
    axes.legend(loc='best', fontsize=9)
    if data.get('software_fixture_only') is True:
        axes.text(.5, .02, 'SOFTWARE FIXTURE ONLY — NOT NATIVE RESULTS', ha='center', va='bottom',
                  transform=axes.transAxes, color='#a12a20', fontsize=10,
                  bbox={'facecolor': 'white', 'edgecolor': 'none', 'alpha': .9})
    return result


def render(data, *, dpi=300):
    image = figure(data)
    png, pdf = io.BytesIO(), io.BytesIO()
    try:
        image.savefig(png, format='png', dpi=dpi, metadata={'Software': 'genus_random standalone reporting source'})
        image.savefig(pdf, format='pdf', metadata={'Title': 'Best verified feasible mapped cell area',
            'Subject': 'Software fixture only; not native results' if data.get('software_fixture_only') else 'Frozen TT synthesis contract; library_area',
            'Creator': 'genus_random standalone reporting source', 'CreationDate': None, 'ModDate': None})
        return png.getvalue(), pdf.getvalue()
    finally:
        image.clear()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-json', type=Path, default=Path(__file__).with_name('verified_area_data.json'))
    parser.add_argument('--output-dir', type=Path, default=Path(__file__).parent)
    parser.add_argument('--expected-python')
    parser.add_argument('--expected-matplotlib')
    parser.add_argument('--expected-matplotlib-module')
    parser.add_argument('--deadline-utc', type=float)
    parser.add_argument('--dpi', type=int, default=300)
    args = parser.parse_args()
    # This source can run directly from src/genus_random, whose packaging.py
    # must not shadow matplotlib's unrelated third-party packaging dependency.
    source_directory = Path(__file__).resolve().parent
    sys.path[:] = [entry for entry in sys.path if Path(entry).resolve() != source_directory]
    import matplotlib
    if args.expected_python and sys.version.split()[0] != args.expected_python:
        raise ValueError('Configured plotting Python version changed')
    if args.expected_matplotlib and matplotlib.__version__ != args.expected_matplotlib:
        raise ValueError('Configured matplotlib version changed')
    if args.expected_matplotlib_module and os.path.normcase(str(Path(matplotlib.__file__).resolve())) != os.path.normcase(str(Path(args.expected_matplotlib_module).resolve())):
        raise ValueError('Configured matplotlib module location changed')
    def guard():
        if args.deadline_utc is not None and time.time() >= args.deadline_utc:
            raise ValueError('The original plotting deadline expired')
    guard()
    data = json.loads(args.source_json.read_text(encoding='utf-8'))
    png, pdf = render(data, dpi=args.dpi)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for suffix, content in (('png', png), ('pdf', pdf)):
        guard()
        (args.output_dir / (STEM + '.' + suffix)).write_bytes(content)
        guard()
    metadata = {'schema': 'standalone_scientific_plot_runtime_v1', 'python': sys.version.split()[0],
        'python_executable': sys.executable, 'matplotlib': matplotlib.__version__,
        'matplotlib_module': matplotlib.__file__, 'backend': 'Agg', 'png_dpi': args.dpi,
        'formats': ['png', 'pdf'], 'source': str(Path(__file__).resolve()), 'data': str(args.source_json.resolve()),
        'software_fixture_only': data.get('software_fixture_only') is True}
    guard()
    (args.output_dir / 'plot_runtime.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    guard()
    print(json.dumps(metadata))


if __name__ == '__main__':
    main()
