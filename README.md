# Originals Audit

**Which files in my export have an identical copy in my photo library?** This offline Python script reads Google Takeout ZIPs or loose files and compares each entry with a local folder of originals using SHA-256. It works even if the importer renamed the photos. It checks extensionless files and keeps same-path entries from separate ZIPs distinct.

This is an independent pilot for people with filesystem access. No network, account, API key or third-party packages required. It reads both inputs and writes a new report folder. It cannot tell you what appears in the Immich app or whether it is safe to delete anything. **Keep independent backups.**

## Try it in a minute

[Download the code](https://github.com/tyb0d/originals-audit/archive/refs/heads/main.zip), unzip it and open a terminal in the extracted folder. Use Python 3.10 or newer. On Windows, substitute `py` for `python3`.

```sh
python3 -m unittest
python3 example.py
python3 audit.py example/source --originals example/destination --out example-review
```

Open `example-review/audit.html` and expand a row. Expect exit code 1. The example deliberately omits two files.

| Source entry | Expected result |
| --- | --- |
| Part 1, year/same.jpg | Matched to a renamed copy |
| Part 1, album/copy.jpg | Repeated match to that same copy |
| Part 2, year/same.jpg | Unmatched despite identical filename and size |
| Part 2, motion | Unmatched extensionless file |

The example uses simulated bytes. The tests also cover broken ZIPs, repeated missing files, input overlap and HTML escaping.

## Check a real migration

Start with a small, trusted export and a separate, stable copy or read-only mount of the corresponding original files. Finish copying first. Do not include trash, thumbnail caches, backups or the source itself in your destination. A match in the wrong directory can mislead you. Avoid overlapping mounts.

```sh
python3 audit.py "/path/to/takeout-parts" --originals "/path/to/originals" --out "review-01"
```

You can also pass several individual ZIP paths or folders before `--originals`. A source folder includes loose files and ZIP members. Avoid mixing extracted copies with their ZIPs. Nested ZIPs and all destination files are read as stored. Choose a fresh report directory outside both inputs each time.

For Immich, check where your originals actually live. A single directory might cover only part of your library. An unindexed or trashed file can still be present on disk. This tool does not inspect the database, accounts, albums, timestamps or Live Photo associations.

## Read the results

- **Destination issue / Unreadable** — resolve read errors, skipped links and empty files before interpreting unmatched entries.
- **Unmatched** — no equal hash in the readable destination. Edits, metadata rewrites and non-media files can explain differences.
- **Matched / Repeated match** — a destination file has the same SHA-256. Several source entries can share one destination. A repeated source with no destination match remains unmatched.
- **Sidecar** — JSON, XMP and AAE files are reported separately. Their contents are not interpreted.

Keep `audit.csv` and `audit.html` private. They contain paths and hashes. Exit 0 means no unmatched non-sidecar entries or read issues in this scan. Exit 1 requests review. Exit 2 signals an invocation or output error. This script reads every file, keeps rows in memory and can produce large HTML reports. It cannot check for missing export parts, decode media or verify recoverability.

## Pilot feedback

Compare the result with your usual check. Independently confirm unmatched originals before counting them. A zero result is useful too. Please share only aggregate counts of files checked, unmatched entries and newly confirmed omissions. Keep photos, paths, logs, hashes and report files private.

Built with ChatGPT assistance. Tested with generated data. Real-world feedback is welcome.
