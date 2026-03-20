import argparse
import subprocess
import sys

def main():
    parser = argparse.ArgumentParser(description='Mark an opportunity as WON.')
    parser.add_argument('notice_id')
    parser.add_argument('--value', default='', help='Estimated contract value')
    parser.add_argument('--notes', default='')
    args = parser.parse_args()

    print(f"Logging WON outcome for {args.notice_id}...")
    subprocess.run([
        sys.executable, 'scripts/log_outcome.py',
        args.notice_id, 'WON',
        '--estimated-value', args.value,
        '--notes', args.notes
    ], check=True)

if __name__ == '__main__':
    main()
