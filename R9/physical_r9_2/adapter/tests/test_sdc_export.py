"""Local Tcl mocks prove only helper mechanics, never Innovus qualification.

The link cases interpose Tcl lstat in the mock interpreter so these cases run
on Windows without requiring symlink privileges. No security settings change.
"""
from pathlib import Path
import os
import tempfile
import tkinter
import unittest

HERE=Path(__file__).resolve().parent
HELPER=HERE.parent/'sdc_export.tcl'
SDC='create_clock -name clk -period 1000 [get_ports clk]\nset_input_delay 200 -clock clk [get_ports cs]\nset_output_delay 200 -clock clk [get_ports error]\n'

MOCK=r'''
proc ::mock_write {path text} {
    set c [open $path {WRONLY CREAT EXCL}]
    fconfigure $c -translation lf -encoding utf-8
    puts -nonewline $c $text
    close $c
}
proc ::mock_implementation {args} {
    incr ::calls
    set ::seen_args $args
    set ::seen_cwd [pwd]
    if {$args ne {-view R9_TT}} {error "wrong invocation arguments"}
    switch -- $::mode {
        no_file {return {}
        }
        return_only {return $::sdc}
        empty {::mock_write arbitrary_name.sdc {}}
        log_only {::mock_write arbitrary_name.sdc "INFO: exporting timing constraints\n"}
        comment_only {::mock_write arbitrary_name.sdc "# create_clock -period 1000 clk\n# set_input_delay 200 cs\n"}
        clock_only {::mock_write arbitrary_name.sdc "create_clock -period 1000 clk\n"}
        multiple {::mock_write first.sdc $::sdc;::mock_write second.sdc $::sdc}
        hidden_extra {::mock_write first.sdc $::sdc;::mock_write .unexpected {log}}
        directory {file mkdir not_a_file}
        output_link {::mock_write linked.sdc $::sdc;lappend ::mock_link_paths [file normalize linked.sdc]}
        error {::mock_write partial.sdc $::sdc;error "mock native command failure"}
        exceptional_return {return -code return -level 2 "unexpected nonlocal return"}
        destination_appears {::mock_write arbitrary_name.sdc $::sdc;::mock_write $::requested_target {existing user data}}
        changes_cwd {::mock_write unknown_basename.sdc $::sdc;cd ..}
        default {::mock_write unknown_basename.sdc $::sdc}
    }
    return {ordinary tool return value, not assumed to be SDC}
}
proc ::write_sdc {args} {::mock_implementation {*}$args}
# Only the lstat type response is mocked for selected generated paths.
rename ::file ::real_file
proc ::file {subcommand args} {
    if {$subcommand eq "lstat"} {
        set path [lindex $args 0]
        if {[lsearch -exact $::mock_link_paths [::real_file normalize $path]]>=0} {
            if {[llength $args]==2} {upvar 1 [lindex $args 1] out;array set out {type link size 1};return}
            return {type link size 1}
        }
        if {[llength $args]==2} {return [uplevel 1 [list ::real_file lstat {*}$args]]}
    }
    return [uplevel 1 [list ::real_file $subcommand {*}$args]]
}
'''


class ExportHelperTests(unittest.TestCase):
    def setUp(self):
        self.original_cwd=Path.cwd()
        parent=HERE/'.test_tmp';parent.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix='sdc_',dir=parent)
        self.base=Path(self.temp.name).resolve()
        if not self.base.is_relative_to(parent.resolve()):raise AssertionError('Test temporary path escaped its explicit workspace')
        self.owned=self.base/'output';self.owned.mkdir()
        self.caller=self.base/'caller';self.caller.mkdir()
        self.target=self.owned/'imported.sdc'
        self.tcl=tkinter.Tcl()
        self.tcl.call('source',str(HELPER))
        self.tcl.setvar('mode','valid');self.tcl.setvar('calls',0);self.tcl.setvar('sdc',SDC)
        self.tcl.setvar('requested_target',str(self.target));self.tcl.setvar('mock_link_paths',())
        self.tcl.eval(MOCK)
        self.tcl.call('cd',str(self.caller))

    def tearDown(self):
        os.chdir(self.original_cwd)
        # Only the newly created, verified test workspace is removed.
        self.temp.cleanup()

    def run_export(self,mode='valid',target=None,view='R9_TT'):
        self.tcl.setvar('mode',mode)
        return self.tcl.call('r9_2_export_sdc',str(self.owned),str(target or self.target),view)

    def field(self,record,*keys):
        value=self.tcl.call('dict','get',record,*keys)
        return str(self.tcl.call('format','%s',value))

    def evidence(self):
        paths=list(self.owned.glob('.r9_2_sdc_export_*/evidence.tcllist'))
        self.assertEqual(len(paths),1)
        return paths[0],paths[0].read_text(encoding='utf-8')

    def assert_failure(self,mode,pattern,target=None):
        with self.assertRaisesRegex(tkinter.TclError,pattern):self.run_export(mode,target)
        self.assertEqual(Path(self.tcl.eval('pwd')).resolve(),self.caller)
        path,data=self.evidence()
        self.assertEqual(self.field(data,'status'),'error')
        self.assertEqual(int(self.field(data,'cwd_restored')),1)
        return path,data

    def test_discovers_unknown_basename_without_filename_or_redirect(self):
        record=self.run_export()
        self.assertEqual(self.target.read_bytes(),SDC.encode())
        self.assertEqual(self.tcl.splitlist(self.tcl.getvar('seen_args')),('-view','R9_TT'))
        self.assertEqual(Path(self.tcl.eval('pwd')).resolve(),self.caller)
        self.assertEqual(self.field(record,'status'),'exported')
        self.assertEqual(int(self.field(record,'native_qualification_claim')),0)
        source=Path(str(self.field(record,'source')))
        self.assertEqual(source.name,'unknown_basename.sdc')
        self.assertTrue(source.is_file())
        self.assertEqual(Path(str(self.tcl.getvar('seen_cwd'))).resolve(),source.parent)
        self.assertNotEqual(source.parent,self.target.parent)
        self.assertEqual(self.tcl.splitlist(self.field(record,'substantive_commands')),('create_clock','set_input_delay','set_output_delay'))
        self.evidence()

    def test_proc_namespace_and_body_provenance_are_retained(self):
        record=self.run_export()
        self.assertEqual(self.field(record,'command_before','resolved'),'::write_sdc')
        self.assertEqual(int(self.field(record,'command_before','is_proc')),1)
        self.assertIn('mock_implementation',self.field(record,'command_before','proc_body'))
        self.assertEqual(self.field(record,'command_before'),self.field(record,'command_after'))

    def test_alias_provenance_is_retained(self):
        self.tcl.eval('rename ::write_sdc {};interp alias {} ::write_sdc {} ::mock_implementation')
        record=self.run_export()
        self.assertEqual(int(self.field(record,'command_before','is_alias')),1)
        self.assertEqual(self.tcl.splitlist(self.field(record,'command_before','alias_target')),('::mock_implementation',))

    def test_nested_declared_target_is_supported(self):
        parent=self.owned/'reports'/'place';parent.mkdir(parents=True)
        target=parent/'effective.sdc';self.run_export(target=target)
        self.assertEqual(target.read_bytes(),SDC.encode())

    def test_no_file_and_returned_sdc_text_are_rejected(self):
        for mode in ('no_file','return_only'):
            with self.subTest(mode=mode):
                # Separate exports retain distinct failed attempts.
                with self.assertRaisesRegex(tkinter.TclError,'exactly one'):self.run_export(mode)
        self.assertEqual(Path(self.tcl.eval('pwd')).resolve(),self.caller)
        self.assertFalse(self.target.exists())
        self.assertEqual(len(list(self.owned.glob('.r9_2_sdc_export_*/evidence.tcllist'))),2)

    def test_multiple_outputs_are_rejected_and_preserved(self):
        path,_=self.assert_failure('multiple','exactly one')
        self.assertEqual(len(list((path.parent/'files').iterdir())),2)
        self.assertFalse(self.target.exists())

    def test_hidden_companion_output_is_not_ignored(self):
        self.assert_failure('hidden_extra','exactly one')
        self.assertFalse(self.target.exists())

    def test_empty_output_is_rejected(self):self.assert_failure('empty','empty')

    def test_logs_comments_and_clock_only_are_not_substantive_project_sdc(self):
        for mode in ('log_only','comment_only','clock_only'):
            with self.subTest(mode=mode),self.assertRaisesRegex(tkinter.TclError,'substantive'):self.run_export(mode)
        self.assertEqual(Path(self.tcl.eval('pwd')).resolve(),self.caller)
        self.assertFalse(self.target.exists())

    def test_output_directory_is_rejected(self):self.assert_failure('directory','regular file')

    def test_mock_lstat_output_symlink_is_rejected(self):self.assert_failure('output_link','regular file')

    def test_mock_lstat_parent_symlink_is_rejected(self):
        parent=self.owned/'linked';parent.mkdir()
        self.tcl.setvar('mock_link_paths',(str(parent).replace('\\','/'),))
        self.assert_failure('valid','symlink',target=parent/'effective.sdc')
        self.assertEqual(int(self.tcl.getvar('calls')),0)

    def test_existing_destination_is_never_overwritten(self):
        self.target.write_bytes(b'original bytes')
        self.assert_failure('valid','already exists')
        self.assertEqual(self.target.read_bytes(),b'original bytes')
        self.assertEqual(int(self.tcl.getvar('calls')),0)

    def test_destination_appearing_during_command_is_preserved(self):
        self.assert_failure('destination_appears','appeared during export')
        self.assertEqual(self.target.read_bytes(),b'existing user data')

    def test_target_escape_is_rejected_before_command(self):
        self.assert_failure('valid','escapes',target=self.base/'outside.sdc')
        self.assertEqual(int(self.tcl.getvar('calls')),0)

    def test_command_error_restores_cwd_and_retains_partial_output(self):
        path,data=self.assert_failure('error','mock native command failure')
        self.assertEqual(int(self.field(data,'command_return_code')),1)
        self.assertTrue((path.parent/'files/partial.sdc').is_file())
        self.assertFalse(self.target.exists())

    def test_nonlocal_tcl_return_fails_closed(self):
        self.assert_failure('exceptional_return','Tcl code 2')
        self.assertFalse(self.target.exists())

    def test_tool_cwd_change_does_not_escape_final_restore(self):
        record=self.run_export('changes_cwd')
        self.assertEqual(self.field(record,'status'),'exported')
        self.assertEqual(Path(self.tcl.eval('pwd')).resolve(),self.caller)

    def test_missing_command_fails_closed(self):
        self.tcl.eval('rename ::write_sdc {}')
        self.assert_failure('valid','unavailable')
        self.assertEqual(int(self.tcl.getvar('calls')),0)

    def test_invalid_view_fails_before_command(self):
        with self.assertRaisesRegex(tkinter.TclError,'Invalid declared'):self.run_export(view='')
        self.assertEqual(int(self.tcl.getvar('calls')),0)
        self.assertEqual(Path(self.tcl.eval('pwd')).resolve(),self.caller)


if __name__=='__main__':unittest.main()
