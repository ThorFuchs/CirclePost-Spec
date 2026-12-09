#!/usr/bin/env python3
"""Reuse the exact CR-W02 persistent SQLite lab; no historical authority model."""
import json, subprocess
from pathlib import Path
root=Path(__file__).resolve().parent.parent
lab=root/'providers/cloudflare/research/cr-w02-smoke/local.mjs'
r=subprocess.run(['node',str(lab)],capture_output=True,text=True,timeout=90,check=True)
print(r.stdout,end='')
report=json.loads(r.stdout.splitlines()[-1])
assert report['kind']=='LOCAL_SQLITE_DESIGN_SMOKE' and report['tests']==36 and len(report['passed'])==36
assert report['rollbackBoundary']=={'flaggedBlocked':True,'silentRollbackRevivesOldKey':True,'qualification':'OBSERVED_LIMIT_NOT_SECURITY_PASS'}
assert report['actualConformance']==report['cloudflareProduction']=='NOT_RUN'
print('PASS B3 backup-sql bounded lab replay: current-state restart and explicit known-incident fail-stop; silent whole-domain rollback observed outside ratified fault model. Artificial tiny offer is a lab fixture, not an advertised CDA offer.')
