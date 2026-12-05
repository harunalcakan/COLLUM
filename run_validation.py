"""Run publication validation without silently skipping missing external dependencies."""
import importlib.util, pathlib, subprocess, sys
p=pathlib.Path(__file__).resolve().parent
required=['numpy','scipy','matplotlib','ase','spglib','gemmi','vtk','PIL','rdkit','tkinter']
missing=[x for x in required if importlib.util.find_spec(x) is None]
if missing:
    sys.exit('Missing application/validation dependencies: '+', '.join(missing)+'\nRun: '+sys.executable+' -m pip install -r requirements-validation.txt (Tkinter may require OS installation)')
out=p/'local_validation';out.mkdir(exist_ok=True)
(out/'environment.txt').write_text(sys.version+'\n'+subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True),encoding='utf-8')
modules='test_builder test_gui test_adsorption test_v05 test_v06 test_v010 test_v011 test_v012 test_v013 test_v014 test_v015 test_v016 test_external test_defects_rc2 test_symmetry_rc4 test_catalog_provenance test_literature_reference test_graphsene_rc7'.split()
for name,args in [('regression',[sys.executable,'-m','unittest','-v',*modules]),('audit',[sys.executable,'audit_release.py','--out',str(out)])]:
    print('Running',name,flush=True)
    r=subprocess.run(args,cwd=p,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
    (out/(name+'.log')).write_text(r.stdout,encoding='utf-8');print(r.stdout)
    if r.returncode or (name=='regression' and 'skipped=' in r.stdout):sys.exit('Validation incomplete; see '+str(out))
print('Local validation passed; Windows/WSLg interactive usability and reference coordinates are separate gates.')
