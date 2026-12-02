import argparse
from pathlib import Path

from pz_unpacker.unpacker import unpack

def main() -> None:
    parser = argparse.ArgumentParser(description='PZ texture unpacker')
    parser.add_argument('-o', '--output', type=Path, default='.')
    parser.add_argument('-d', '--debug', action='store_true')
    parser.add_argument('-m', '--mp', type=int, default=1)
    parser.add_argument('-p', '--page-mode', action='store_true')
    parser.add_argument('packs', nargs='+')
    parse = getattr(parser, 'parse_intermixed_args', parser.parse_args)
    args = parse()
    unpack(args.packs, args.output, args.debug, args.mp, args.page_mode)


if __name__ == '__main__':
    main()
