"""Read-only replay of the signed 27 December archive."""
import argparse
import contest
import compare_trial23
from operator760 import ARCHIVE, ARCHIVE_PIN, bundle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chain', action='store_true', help='Also check historical testnet state')
    args = parser.parse_args()
    report = bundle(ARCHIVE, ARCHIVE_PIN)
    print('Pinned manifest, seals, signatures and simulated scores verified')
    if args.chain:
        contest.verify_chain(report, 1)
        print('Testnet 760 historical roster, external ownership and block hashes verified')
    else:
        print('Offline replay only. Use --chain to check historical registration.')
    print('Hypothetical allocations for Relative. No weight transaction.')
    compare_trial23.compare(ARCHIVE)


if __name__ == '__main__':
    main()
