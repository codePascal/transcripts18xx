#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Convenience wrapper to run the command line interface from the repository.

The actual implementation lives in `transcripts18xx.cli`, which is also
exposed as the `trx` console script when the package is installed.

Usage
-----
$ python main.py G1830 transcript.txt [--skip-verify] [--log-file FILE] [--debug]
"""
from transcripts18xx.cli import main

if __name__ == '__main__':
    main()
