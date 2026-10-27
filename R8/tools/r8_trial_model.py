"""Read-only R7 qualification in an isolated Python process, never R8 imports."""
from pathlib import Path
import argparse
import importlib
import importlib.util
import json
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True);parser.add_argument('--deadline',type=float)
    args=parser.parse_args();root=args.root.resolve()
    package=root/'src/genus_random';name='_r8_frozen_r7_genus_random'
    spec=importlib.util.spec_from_file_location(name,package/'__init__.py',submodule_search_locations=[str(package)])
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    # The frozen evaluator also uses absolute genus_random imports. This alias
    # exists only in this -I child, where no R8 scientific package is imported.
    sys.modules['genus_random']=module
    spec.loader.exec_module(module)
    validator=importlib.import_module(name+'.model_validation')
    sys.modules['genus_random.model_validation']=validator
    result=validator.validate_raw_model_qualification(root,root/'model_candidate/qualification_r7.json',deadline_utc=args.deadline)
    for key,loaded in tuple(sys.modules.items()):
        if key=='genus_random' or key.startswith('genus_random.') or key==name or key.startswith(name+'.'):
            source=getattr(loaded,'__file__',None)
            if source and not Path(source).resolve().is_relative_to(package):
                raise ValueError('Frozen model replay imported a non-R7 scientific helper')
    print(json.dumps(result,sort_keys=True,allow_nan=False))


if __name__=='__main__':main()
