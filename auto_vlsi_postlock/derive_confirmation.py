"""Derive the held-lease adapter without changing the frozen confirmation core."""
from pathlib import Path
from auto_vlsi.common import ContractError,durable_bytes,file_ref,write_json


def derive():
    package=Path(__file__).parent
    source=package.parent/'auto_vlsi/confirmation.py'
    text=source.read_text()
    replacements=[('from .','from auto_vlsi.'),
        ('def confirm(parent, out):','def confirm(parent, out, *, inherited_lock_fd=None):'),
        ('bounded_seconds=protocol["confirmation_budget_s"], parent_campaign=',
         'bounded_seconds=protocol["confirmation_budget_s"], inherited_lock_fd=inherited_lock_fd, parent_campaign=')]
    for old,new in replacements:
        count=text.count(old)
        if count!=1 and old!='from .': raise ContractError('Confirmation adapter derivation differs: '+old)
        text=text.replace(old,new)
    target=package/'confirmation_adapter.py'
    durable_bytes(target,text.encode())
    write_json(package/'confirmation_derivation.json',{'schema_version':'auto_vlsi.confirmation_adapter_derivation.v1',
        'source':file_ref(source),'output':file_ref(target),'changes':['absolute imports from the frozen runtime',
            'forward the already-held existing lease descriptor to the unchanged qualified Session'],
        'new_duration_parameter':False,'parent_selection_or_deadline_changed':False})
    return target


if __name__=='__main__': print(derive())
