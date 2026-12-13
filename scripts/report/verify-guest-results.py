"""Verify imported guest evidence without trusting certificates on the host."""
import argparse
from collections import Counter
import hashlib
import json
import re
from pathlib import Path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def windows_log(path):
    raw=path.read_bytes()
    try: return raw.decode('utf-8-sig')
    except UnicodeDecodeError: return raw.decode('cp866')

def expected_reply(data):
    if len(data)<4 or data[0]!=1 or data[1]>1:
        return None
    length=int.from_bytes(data[2:4],'little')
    if length>4096 or length!=len(data)-4:
        return None
    if data[1]==0: return sum(data[4:])
    value=0
    for b in data[4:]: value ^= b
    return value

def verify(root):
    signed=root/'signed-build/FuzzTemplate.sys'
    signing=json.loads((root/'signed-build/signing.json').read_text(encoding='utf-8-sig'))
    driver_hash=sha(signed)
    result={'signed_driver_sha256':driver_hash,'signing_record_matches':driver_hash.lower()==signing['sha256_after'].lower(),'runs':[]}
    for run in sorted(root.iterdir()):
        if not run.is_dir() or not (run/'manifest.json').exists(): continue
        m=json.loads((run/'manifest.json').read_text(encoding='utf-8-sig'))
        errors=[]
        for name,expected in m['artifacts'].items():
            path=(run/name).resolve()
            if not path.is_relative_to(run.resolve()):
                errors.append('Artifact path escapes run: '+name)
            elif not path.is_file() or sha(path).lower()!=expected.lower():
                errors.append('Missing or changed artifact: '+name)
        cases=[json.loads(line) for line in (run/'logs/cases.jsonl').read_text(encoding='utf-8-sig').splitlines() if line.strip()]
        for c in cases:
            path=run/'inputs'/Path(c['input']).name
            if not path.exists() or sha(path).lower()!=c['sha256'].lower():
                errors.append('Case hash mismatch: '+str(c['case']))
        replies=[]
        for line in (run/'logs/ioctl.log').read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('{'): replies.append(json.loads(line))
        codes=Counter(str(reply['error']) for reply in replies)
        if not (len(cases)==len(replies)==m['executions']): errors.append('Case/response/execution count mismatch')
        for case,reply in zip(cases,replies):
            data=(run/'inputs'/Path(case['input']).name).read_bytes()
            expected=expected_reply(data)
            good=(reply['ok'] and reply['error']==0 and reply['bytes']==4 and reply['value']==expected) if expected is not None else (not reply['ok'] and reply['error']==87 and reply['bytes']==0)
            if not good: errors.append('Unexpected protocol response: case '+str(case['case']))
        if m['driver_sha256'].lower()!=driver_hash.lower(): errors.append('Tested driver differs from imported SYS')
        if m['status']!='completed': errors.append('Run did not complete')
        verifier=windows_log(run/'logs/verifier.log')
        flags=re.search(r'0x[0-9a-fA-F]{8}',verifier)
        result['runs'].append({'run':run.name,'status':m['status'],'executions':m['executions'],
            'started_utc':m['started_utc'],'finished_utc':m['finished_utc'],'seed':m['seed'],
            'artifacts_checked':len(m['artifacts']),'case_hashes_checked':len(cases),
            'unique_input_hashes':len({c['sha256'] for c in cases}),
            'successful_responses':sum(bool(x['ok']) for x in replies),'response_error_codes':dict(codes),
            'crash_files':len(list((run/'crashes').glob('*'))),
            'protocol_responses_checked':min(len(cases),len(replies)),
            'verifier_flags':flags.group(0) if flags else None,'verifier_settings':verifier,
            'additional_verifier_after_sha256':sha(run/'logs/verifier-after.txt') if (run/'logs/verifier-after.txt').exists() else None,
            'errors':errors})
    result['verified']=bool(result['runs']) and result['signing_record_matches'] and all(not r['errors'] for r in result['runs'])
    (root/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    summary={k:v for k,v in result.items() if k!='runs'}
    summary['runs']=[{k:v for k,v in r.items() if k!='verifier_settings'} for r in result['runs']]
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    return result['verified']

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);args=p.parse_args()
    raise SystemExit(0 if verify(args.folder.resolve()) else 1)
