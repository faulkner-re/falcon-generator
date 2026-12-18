#!/usr/bin/env python3
# Falcon Generator by Faulkner Reliability Labs
# A Jekyll-compatible static site generator. Thin entry point; see falcon_generator/cli.py.

import sys

from falcon_generator.cli import main

if __name__ == "__main__":
    sys.exit(main())
