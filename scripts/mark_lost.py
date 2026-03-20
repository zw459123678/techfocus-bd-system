import argparse
import subprocess
import sys

def main():
    parser = argparse.ArgumentParser(description='Mark an opportunity as LOST.')
    parser.add_argument('notice_id')
    parser.add_argument('--reason', default='LOST_UNKNOWN', choices=['LOST', 'LOST_TO_INCUMBENT', 'LOST_UNKNOWN', 'ELIMINATED_NON_COMPLIANT', 'ELIMINATED_TECHNICAL', 'ELIMINATED_PRICE'])
    parser.add_argument('--feedback', default='', help='Agency feedback')
    parser.add_argument('--notes', default='')
    args = parser.parse_args()

    print(f"Logging LOST outcome for {args.notice_id} ({args.reason})...")
    subprocess.run([
        sys.executable, 'scripts/log_outcome.py',
        args.notice_id, args.reason,
        '--agency-feedback', args.feedback,
        '--notes', args.notes
    ], check=True)

if __name__ == '__main__':
    main()
