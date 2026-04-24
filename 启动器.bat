@echo off
chcp 65001 > nul
title Document Extractor
cd /d "%~dp0backend"
start "" python main.py
