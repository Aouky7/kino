#!/usr/bin/env python3
"""Run the same-signer test and retain target-UID logs with a bounded verdict."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import time

ROOT = Path(__file__).resolve().parent
TARGET = 'com.koreplay.ownapp'
COMPONENT = 'com.koreplay.mpvcheck/.PlayerInstrumentation'


def instrumentation_command(adb, run_id, rounds, cycles, controls, decoder_modes):
    command = adb + ['shell', 'am', 'instrument', '-w', '-r', '-e', 'run_id', run_id,
                     '-e', 'rounds', str(rounds), '-e', 'cycles', str(cycles),
                     '-e', 'controls', controls]
    if decoder_modes:
        command += ['-e', 'decoder_modes', 'true']
    return command + [COMPONENT]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--timeout', type=int, default=None)
    parser.add_argument('--rounds', type=int, default=1)
    parser.add_argument('--cycles', type=int, default=2)
    parser.add_argument('--controls', choices=['true', 'false'], default='true')
    parser.add_argument('--decoder-modes', action='store_true')
    args = parser.parse_args()
    if args.timeout is None:
        args.timeout = 420 if args.decoder_modes else 150
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', args.run_id):
        parser.error('Use a safe, unique run id')
    if not 10 <= args.timeout <= 600 or not 1 <= args.rounds <= 5 or not 0 <= args.cycles <= 10:
        parser.error('Invalid bounds')
    destination = ROOT / 'evidence' / args.run_id
    destination.mkdir(parents=True, exist_ok=False)
    adb = ['adb'] + (['-s', os.environ['ANDROID_SERIAL']] if os.environ.get('ANDROID_SERIAL') else [])

    def query(*parts):
        return subprocess.run(adb + list(parts), capture_output=True, text=True, timeout=20, check=True).stdout

    identity = query('shell', 'cmd', 'package', 'list', 'packages', '-U', TARGET)
    match = re.search(r'package:' + re.escape(TARGET) + r' uid:(\d+)', identity)
    if not match:
        raise RuntimeError('Target UID not found')
    uid = match.group(1)
    start = time.time()
    record = {'runId': args.run_id, 'startedUnix': start, 'targetUid': int(uid),
              'decoderModes': args.decoder_modes}
    (destination / 'exit-info-before.txt').write_text(query('shell', 'dumpsys', 'activity', 'exit-info', TARGET))
    with (destination / 'logcat.txt').open('w') as logs, (destination / 'instrumentation.txt').open('w') as output, (destination / 'instrumentation-stderr.txt').open('w') as errors:
        log = subprocess.Popen(adb + ['logcat', '--uid=' + uid, '-v', 'threadtime', '-T', '1'], stdout=logs, stderr=subprocess.STDOUT)
        command = instrumentation_command(adb, args.run_id, args.rounds, args.cycles, args.controls, args.decoder_modes)
        record['command'] = command
        test = subprocess.Popen(command, stdout=output, stderr=errors)
        try:
            record['instrumentationAdbExit'] = test.wait(timeout=args.timeout)
            record['timedOut'] = False
        except subprocess.TimeoutExpired:
            record['timedOut'] = True
            # Stop this test process only; no settings, history, or plugin files are cleared.
            record['timeoutStop'] = subprocess.run(adb + ['shell', 'am', 'force-stop', TARGET], capture_output=True, text=True, timeout=20).returncode
            try:
                record['instrumentationAdbExit'] = test.wait(timeout=5)
            except subprocess.TimeoutExpired:
                test.terminate()
                record['instrumentationAdbExit'] = test.wait(timeout=5)
        finally:
            log.terminate()
            try:
                record['logcatExit'] = log.wait(timeout=5)
            except subprocess.TimeoutExpired:
                log.kill()
                record['logcatExit'] = log.wait(timeout=5)
    record['endedUnix'] = time.time()
    (destination / 'exit-info-after.txt').write_text(query('shell', 'dumpsys', 'activity', 'exit-info', TARGET))
    text = (destination / 'instrumentation.txt').read_text()
    events = [json.loads(line.split('event=', 1)[1]) for line in text.splitlines() if line.startswith('INSTRUMENTATION_STATUS: event=')]
    (destination / 'events.json').write_text(json.dumps(events, ensure_ascii=False, indent=2) + '\n')
    summaries = [item for item in events if item['event'] == 'summary']
    record['passed'] = not record['timedOut'] and len(summaries) == 1 and summaries[0]['allPassed'] is True
    record['assertions'] = sum(item.get('event') == 'assertion' and item.get('passed') is True for item in events)
    record['events'] = len(events)
    record['lastEvents'] = [{key: value for key, value in event.items() if key != 'base64'} for event in events[-3:]]
    (destination / 'launch.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(record, ensure_ascii=False, indent=2))
    raise SystemExit(0 if record['passed'] else 1)


if __name__ == '__main__':
    main()
