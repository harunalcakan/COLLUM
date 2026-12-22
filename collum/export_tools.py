"""Save actual single-format files or a multi-format ZIP, with provenance."""
from pathlib import Path
import tempfile, zipfile, shutil, os
from molecule_io import export_bundle
FORMATS={
 'xyz':('Extended XYZ','.xyz','structure.xyz'),
 'cif':('CIF','.cif','structure.cif'),
 'vasp':('VASP POSCAR','.vasp','POSCAR'),
 'qe':('Quantum ESPRESSO geometry cards','.in','qe_geometry.in'),
 'pdb':('PDB','.pdb','structure.pdb'),
 'gaussian':('Gaussian input','.gjf','finite_cluster.gjf'),
}
def normalized_path(path,formats):
    formats=list(formats)
    if not formats or len(set(formats))!=len(formats) or any(k not in FORMATS for k in formats):raise ValueError('Select at least one valid format.')
    p=Path(path); ext='.zip' if len(formats)>1 else FORMATS[formats[0]][1]
    if len(formats)==1 and formats[0]=='vasp' and p.name.upper()=='POSCAR':return p
    if len(formats)==1 and formats[0]=='gaussian' and p.suffix.lower()=='.com':return p
    return p if p.suffix.lower()==ext else p.with_suffix(ext) if p.suffix else p.with_name(p.name+ext)
def destinations(path,formats):
    p=normalized_path(path,formats)
    return [p] if len(formats)>1 else [p,p.with_name(p.name+'.metadata.json')]
def save_outputs(path,sy,p,c,meta,formats,charge=None,mult=None,finite_cluster=None,overwrite=False):
    formats=list(formats);out, *sidecars=destinations(path,formats)
    if not out.parent.is_dir():raise ValueError('Output directory does not exist.')
    targets=[out,*sidecars]
    if any(t.exists() and not t.is_file() for t in targets):raise ValueError('Output destination is not a regular file.')
    if not overwrite and any(t.exists() for t in targets):raise FileExistsError('Output or metadata already exists.')
    with tempfile.TemporaryDirectory(prefix='.grs-export-',dir=out.parent) as d:
        tmp=Path(d);bundle=tmp/'bundle';export_bundle(bundle,sy,p,c,meta,formats,charge,mult,finite_cluster)
        if len(formats)>1:
            stage=tmp/'archive.zip'
            with zipfile.ZipFile(stage,'w',compression=zipfile.ZIP_DEFLATED) as z:
                for f in sorted(bundle.iterdir()):z.write(f,f.name)
            os.replace(stage,out)
        else:
            # The finite geometry is retained exactly in the metadata sidecar.
            os.replace(bundle/FORMATS[formats[0]][2],out)
            os.replace(bundle/'metadata.json',sidecars[0])
    return targets
