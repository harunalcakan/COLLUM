"""Attach private distribution documentation and build-environment notices."""
from pathlib import Path
import shutil, argparse
ROOT=Path(__file__).resolve().parents[1]
def stage(dist, evidence, identity, root=ROOT):
    dist,evidence,identity,root=map(Path,(dist,evidence,identity,root))
    if not dist.is_dir():raise ValueError('Application distribution directory missing.')
    for source,target in [('README_DIST.md','README_DIST.md'),('THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.md'),('LICENSE.proposed.txt','LICENSE_PROPOSED_NOT_APPROVED.txt')]:
        shutil.copyfile(root/source,dist/target)
    notices=dist/'build_dependency_notices';notices.mkdir(exist_ok=True)
    shutil.copyfile(evidence/'build_dependency_inventory.json',notices/'build_dependency_inventory.json')
    if (evidence/'notices').is_dir():shutil.copytree(evidence/'notices',notices/'notices',dirs_exist_ok=True)
    shutil.copyfile(identity,dist/'BUILD_IDENTITY.json')
    print('Private distribution documentation staged.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dist',type=Path,default=ROOT/'dist/COLLUM');p.add_argument('--evidence',type=Path,default=ROOT/'packaging_evidence');p.add_argument('--identity',type=Path,default=ROOT/'build/collum_build_identity.json');a=p.parse_args();stage(a.dist,a.evidence,a.identity)
