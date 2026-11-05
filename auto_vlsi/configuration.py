"""Resolved immutable configuration assembly; no target quality optimization."""
from dataclasses import asdict
import importlib.metadata
from pathlib import Path
import sys
from .common import ContractError, file_ref
from .contracts import AES_SOURCES, DesignSpec, RECIPES
from .leaf_check import Icarus


def implementation_files(checkout):
    checkout = Path(checkout).resolve()
    files = list((checkout/'auto_vlsi').glob('*.py'))
    files += list((checkout/'auto_vlsi/native').glob('*'))
    files += list((checkout/'auto_vlsi/tools').glob('*.py'))
    files += list((checkout/'auto_vlsi_tests').glob('*.py'))
    files += list((checkout/'R9/native/scientific').glob('*.py'))
    return [file_ref(p) for p in sorted(set(files)) if p.is_file()]


def proof_contract(original):
    return {'schema_version':'auto_vlsi.aes_equivalence_contract.v1','ports':original['ports'],
        'clock':'clk','reset':'reset_n','reset_kind':'asynchronous_active_low','all_outputs_every_cycle':True,
        'initial_state':'native_sequential_correspondence_no_forced_state','added_assumptions':[],
        'original_undefined_behavior':'Original array-index/default X space remains undefined; no new invalid-cycle output exception or input/reset constraint is added',
        'key_lengths':[128,256],'directions':['encrypt','decrypt'],'cycle_alignment':'original_exact',
        'control_sequences':'original_all_unconstrained_inputs','key_expansion':'complete_original'}


def proof_profile(checkout, tool, resolved):
    return {'tool':tool,'template':file_ref(Path(checkout)/'auto_vlsi/native/prove_template.do'),
        'models':[file_ref(p) for p in resolved['libraries']],'compare_threads':'1,2',
        'x_handling':{'C1':{'golden':'E','revised':'E'},'C2':{'golden':'DC','revised':'E'}},
        'flatten_model':{'dff_to_dlat_feedback':False,'dff_to_dlat_zero':False,
            'sequential_constant':{'C1':False,'C2':True},'sequential_constant_x_to':'NONE'},
        'x_handling_scope':'C1 couples original existing undefined source choices as pseudo inputs; C2 retains standard RTL-defined-space refinement with revised-X error checking',
        'x_handling_reference':'/tools/cadence/CONFRML/21.20/doc/Conformal_Ref/LEC_Ref_commands.html: SET X CONVERSION',
        'assumptions':[],'scope':'unrestricted_full_top_sequential'}


def resolved_protocol(checkout, *, catalog_root, original, platform, resolved, resource_profile, tools, icarus, cell_policy):
    from .common import read_json
    checkout, catalog_root = Path(checkout).resolve(), Path(catalog_root).resolve()
    versions = {n:importlib.metadata.version(n) for n in ('pyslang','numpy','jsonschema')}
    if versions != {'pyslang':'12.1.0','numpy':'2.3.4','jsonschema':'4.25.1'}:
        raise ContractError('Native analysis package versions differ from the pinned qualified set')
    catalog = read_json(catalog_root/'catalog.json')
    spec = DesignSpec('aes',AES_SOURCES)
    return {'schema_version':'auto_vlsi.protocol.v1','configuration_state':'RESOLVED_NATIVE_QUALIFICATION',
        'project_id':'AUTO_VLSI_20261104','design_spec':spec.record(),'original_sources':original['source_manifest'],
        'original_source_root':str(checkout/'auto_vlsi/vendor/secworks_aes'),
        'platform':platform,'resource_profile':resource_profile,
        'host_registry_path':str(checkout.parent/'AUTO_VLSI_HOST_REGISTRY_20261104.json'),
        'technology_store_path':str(checkout/'technology_store'),
        'technology_interpretation':{'profile':'ASAP7_LVT_TT_exact_library_area_and_scaled_LEF_v1'},
        'timing':{'period_s':1e-9,'output_load_F':2.5727120000000004e-15,'setup_uncertainty_s':50e-12,
            'hold_uncertainty_s':20e-12,'clock_transition_s':20e-12,'input_transition_s':50e-12,
            'input_delay_max_s':200e-12,'input_delay_min_s':0.,'output_delay_max_s':200e-12,'output_delay_min_s':0.,'max_transition_s':200e-12},
        'catalog':{'root':str(catalog_root),'manifest':file_ref(catalog_root/'catalog.json'),'sha256':catalog['sha256']},
        'qualified_recipes':[r.code for r in RECIPES],'recipes':[asdict(r) for r in RECIPES],
        'equivalence_contract':proof_contract(original),'proof_profile':proof_profile(checkout,tools['lec'],resolved),
        'genus_profile':{'producer':file_ref(checkout/'auto_vlsi/native/synthesize.tcl'),'tool':tools['genus'],
            'native_seed_policy':'installed tool defaults; no user seed command in the frozen producer; fresh replay reports observed variability'},
        'cell_policy':{'dont_use_cells':cell_policy['dont_use_cells'],'source':'exact selected library plus actual fixed-flow readbacks'},
        'implementation_files':implementation_files(checkout),'native_tools':[file_ref(sys.executable),tools['genus']['file'],tools['lec']['file']]+Icarus(**icarus).fingerprint()['files'],
        'python':{'file':file_ref(sys.executable),'version':sys.version,'packages':versions},'icarus':icarus,
        'search':{'seed':20261104,'policy':'rolling_anchors_actual_pairs_reference_factor_ridge_v1','ridge_mean_loss_lambda':.10,
            'model_gate':{'measurements':8,'distinct_rtls':4,'recipes':2},'new_rtl_exploration_after_cached_recipes':2},
        'main_budget_s':18000,'acceptance_cleanup_allowance_s':90,'confirmation_budget_s':21600,
        'entry_recheck_root':str(checkout/'entry_rechecks'),
        'development_deadline':None,'fixed_early_cutoff':None,'timeout_area_penalty':None,
        'optional':{'hierarchical_c1':False,'stage_aware_scheduler':False,'method_comparison':False,'physical_profile':None},
        'cache_policy':{'immutable_technology':'shared_by_content','target_C1':'same_campaign_single_flight','target_PPA':'fresh_each_trial','qualification_target_history_import':False}}
