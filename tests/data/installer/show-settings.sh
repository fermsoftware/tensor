#!/usr/bin/env bash

# Prints everything that the installer changes.

cat /etc/apt/sources.list.d/*
dpkg --print-foreign-architectures
dpkg-query --show --showformat '${Package}:${Architecture}\n'
