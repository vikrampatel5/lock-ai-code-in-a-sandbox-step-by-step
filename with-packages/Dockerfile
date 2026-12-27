# Packages go in while the network is still on. The script runs later with no network.
# NOT BUILT YET. See ../NOT-TESTED.md
FROM python:3.13-slim
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt
