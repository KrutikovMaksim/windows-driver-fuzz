"""Standard-library orchestration; .yaml configuration uses JSON (a YAML subset)."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import shutil
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]

def config(name):
    return json.loads((ROOT / 'config' / (name + '.yaml')).read_text(encoding='utf-8'))

def tool(name):
    value = config('tools')['paths'].get(name, name)
    found = shutil.which(value)
    if not found:
        raise RuntimeError(f'Tool unavailable: {name} ({value})')
    return found

def call(args, log=None, env=None, timeout=None):
    if log:
        with open(log, 'ab') as f:
            f.write((json.dumps([str(x) for x in args]) + '\n').encode())
            p = subprocess.run([str(x) for x in args], cwd=ROOT, stdout=f,
                               stderr=subprocess.STDOUT, env=env, timeout=timeout)
    else:
        p = subprocess.run([str(x) for x in args], cwd=ROOT, env=env, timeout=timeout)
    if p.returncode:
        raise RuntimeError(f'Exit {p.returncode}: {args[0]} (see {log})')

def binary(profile, name):
    return ROOT / 'build' / profile / (name + ('.exe' if os.name == 'nt' else ''))

def build(profile):
    call([tool('cmake'), '--preset', profile])
    call([tool('cmake'), '--build', '--preset', profile])

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def new_run(mode, profile):
    run = ROOT / 'results' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
    for name in ('logs','coverage','crashes','corpus','reports','inputs','config'):
        (run / name).mkdir(parents=True, exist_ok=True)
    for path in (ROOT/'config').glob('*.yaml'):
        shutil.copy2(path, run/'config'/path.name)
    for name in ('CMakeLists.txt','CMakePresets.json'):
        if (ROOT/name).exists(): shutil.copy2(ROOT/name,run/'config'/name)
    cache=ROOT/'build'/profile/'CMakeCache.txt'
    if cache.exists(): shutil.copy2(cache,run/'config/CMakeCache.txt')
    for path in (ROOT/'fuzz/corpus').iterdir():
        if path.is_file():
            shutil.copy2(path, run/'corpus'/path.name)
    manifest = {'schema':1,'mode':mode,'profile':profile,'started_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
                'platform':platform.platform(),'python':sys.version,'status':'running',
                'coverage_scope':'user-mode shared parser only; kernel coverage not collected',
                'saturation_proven':False,'error_sensors':['ASan'] if profile=='asan-coverage' else [],
                'files':{str(p.relative_to(ROOT)):digest(p) for folder in ('src','fuzz/harness','config') for p in (ROOT/folder).rglob('*') if p.is_file()}}
    (run/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return run, manifest

def save(run, manifest):
    (run/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')

def coverage(run, profile):
    profiles = list((run/'coverage').glob('*.profraw'))
    if not profiles:
        raise RuntimeError('No raw LLVM profiles; coverage cannot be reported')
    data = run/'coverage/merged.profdata'
    call([tool('llvm-profdata'),'merge','-sparse',*profiles,'-o',data],run/'logs/coverage.log')
    obj = binary(profile,'unit_tests')
    replay = binary(profile,'replay')
    args=[tool('llvm-cov'),'export',obj,'-object',replay,f'-instr-profile={data}']
    with (run/'coverage/coverage.json').open('wb') as f:
        subprocess.run([str(x) for x in args],cwd=ROOT,stdout=f,check=True)
    call([tool('llvm-cov'),'show',obj,'-object',replay,f'-instr-profile={data}',
          '-format=html',f'-output-dir={run / "coverage/html"}'],run/'logs/coverage.log')

def report(run):
    m=json.loads((run/'manifest.json').read_text(encoding='utf-8'))
    lines=['# Протокол испытаний', '',f'Режим: {m["mode"]}',f'Статус: {m["status"]}',
           f'Начало UTC: {m["started_utc"]}',f'Сборка: {m["profile"]}',
           f'Область покрытия: {m["coverage_scope"]}',
           'Насыщение покрытия: не доказано. Ограничение времени не является критерием ДАО.2.',
           'Покрытие драйвера в ядре: не измерено.',
           'Соответствие ДАО: требует проверки полноты поверхности атаки, уровня контроля и приложений.']
    cov=run/'coverage/coverage.json'
    if cov.exists():
        totals=json.loads(cov.read_text())['data'][0]['totals']
        lines += ['', '## LLVM-покрытие пользовательской сборки', '',json.dumps(totals,ensure_ascii=False,indent=2)]
    if 'error' in m:
        lines += ['',f'Ошибка: {m["error"]}']
    if 'executions' in m:
        lines += ['',f'Завершённых IOCTL-вызовов: {m["executions"]}']
    (run/'reports/report.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')

def campaign(args):
    fcfg=config('fuzzing'); target=config('target')
    seconds=args.seconds if args.seconds is not None else fcfg['seconds']
    if seconds<=0: raise ValueError('seconds must be positive')
    if args.mode=='libfuzzer' and args.profile=='regular':
        raise ValueError('libFuzzer requires coverage or asan-coverage profile')
    skip_coverage=getattr(args,'skip_user_coverage',False)
    if skip_coverage and args.mode!='ioctl':
        raise ValueError('--skip-user-coverage is only supported for IOCTL runs')
    run,m=new_run(args.mode,args.profile)
    m['duration_limit_seconds']=seconds
    m['seed']=fcfg['seed']
    env=os.environ.copy()
    env['LLVM_PROFILE_FILE']=os.devnull if skip_coverage else str(run/'coverage/%m-%p.profraw')
    m['user_coverage_collected']=False
    if skip_coverage:
        m['coverage_scope']='not collected; IOCTL execution in kernel, no kernel coverage backend'
    if args.mode=='ioctl':
        m['error_sensors']=['ASan in user-mode harness only'] if args.profile=='asan-coverage' else []
        m['executions']=0
    try:
        for name in (() if skip_coverage else ('cmake','clang','llvm-profdata','llvm-cov')):
            call([tool(name),'--version'],run/'logs/tools.log')
        if args.mode=='ioctl':
            if os.name!='nt': raise RuntimeError('IOCTL requires Windows VM')
            if not (ROOT/'vm/.lab-vm').exists(): raise RuntimeError('Run vm/setup-vm.ps1 inside disposable VM first')
            driver=ROOT / target['driver']
            m['driver_sha256']=digest(driver)
            call(['verifier','/querysettings'],run/'logs/verifier.log')
        names=('unit_tests',) + (() if skip_coverage else ('replay',)) + (('fuzz_protocol',) if args.mode=='libfuzzer' else ('ioctl_client',))
        for name in names:
            path=binary(args.profile,name)
            m.setdefault('binary_sha256',{})[name]=digest(path)
        if args.mode=='ioctl':
            # CTest's copied cache contains absolute host paths. Run the portable
            # prebuilt unit test directly; no build tools are needed in the guest.
            call([binary(args.profile,'unit_tests')],run/'logs/tests.log',env,fcfg['input_timeout'])
        else:
            call([tool('ctest'),'--test-dir',ROOT/'build'/args.profile,'--output-on-failure'],run/'logs/tests.log',env)
        if args.mode=='libfuzzer':
            call([binary(args.profile,'fuzz_protocol'),run/'corpus',f'-max_total_time={seconds}',
                  f'-seed={fcfg["seed"]}',f'-max_len={fcfg["max_input"]}',
                  f'-timeout={fcfg["input_timeout"]}',f'-dict={ROOT / "fuzz/dictionaries/protocol.dict"}',
                  f'-artifact_prefix={run / "crashes"}{os.sep}'],run/'logs/fuzzer.log',env,seconds+60)
        else:
            rng=random.Random(fcfg['seed']); corpus=[p.read_bytes() for p in (run/'corpus').iterdir() if p.is_file()]
            end=time.monotonic()+seconds; count=0
            while time.monotonic()<end:
                data=bytearray(rng.choice(corpus))
                if count%5==0:
                    data=bytearray(rng.randbytes(rng.randint(0,fcfg['max_input'])))
                elif data:
                    data[rng.randrange(len(data))]=rng.randrange(256)
                path=run/'inputs'/f'{count:08d}.bin'; path.write_bytes(data)
                # Persist input before issuing synchronous IOCTL; timeout cannot recover a stuck kernel.
                with (run/'logs/cases.jsonl').open('a',encoding='utf-8') as f:
                    f.write(json.dumps({'case':count,'sha256':digest(path),'input':str(path)})+'\n')
                call([binary(args.profile,'ioctl_client'),target['device'],path],run/'logs/ioctl.log',env,fcfg['input_timeout'])
                count+=1
                m['executions']=count
        # Replay final corpus with instrumented executable, distinct from fuzzer feedback counters.
        if args.profile!='regular' and not skip_coverage:
            for p in (run/'corpus').iterdir():
                if p.is_file(): call([binary(args.profile,'replay'),p],run/'logs/replay.log',env)
            coverage(run,args.profile)
            m['user_coverage_collected']=True
        m['status']='completed'
    except BaseException as e:
        m['status']='failed'; m['error']=str(e)
        raise
    finally:
        m['finished_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
        save(run,m); report(run)
        m['artifacts']={str(p.relative_to(run)):digest(p) for p in run.rglob('*') if p.is_file() and p.name!='manifest.json'}
        save(run,m); print(f'Results: {run}',flush=True)

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build'); b.add_argument('--profile',choices=['regular','coverage','asan-coverage'],default='regular')
    r=sub.add_parser('run'); r.add_argument('--profile',choices=['regular','coverage','asan-coverage'],default='asan-coverage')
    r.add_argument('--mode',choices=['libfuzzer','ioctl'],default='libfuzzer'); r.add_argument('--seconds',type=int)
    r.add_argument('--skip-user-coverage',action='store_true',help='IOCTL-only: use prebuilt targets without LLVM/CMake in the guest; no coverage is collected')
    c=sub.add_parser('coverage'); c.add_argument('run',type=Path); c.add_argument('--profile',default='coverage')
    d=sub.add_parser('report'); d.add_argument('run',type=Path)
    sub.add_parser('check')
    a=p.parse_args()
    if a.command=='build': build(a.profile)
    elif a.command=='run': campaign(a)
    elif a.command=='coverage': coverage(a.run.resolve(),a.profile)
    elif a.command=='report': report(a.run.resolve())
    else:
        missing=[]
        for name in config('tools')['paths']:
            try:
                path=tool(name); print(f'{name}: {path}')
                if name!='ninja': call([path,'--version'])
            except RuntimeError as e:
                print(e); missing.append(name)
        if missing: raise RuntimeError('Missing required tools: '+', '.join(missing))

if __name__=='__main__':
    try: main()
    except Exception as e: print(e,file=sys.stderr); sys.exit(1)
