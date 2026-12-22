# Proving what each program really loads

Use this when several programs read the same rule, setting, price table, schema, or path and you are about to change it. A file can look like the single source while one of the programs quietly loads an old copy.

If one home already exists, every program is known to load it, and there are no other copies, just make the change.

## 1. List how each program really starts

Include services, scheduled jobs, command-line tools, web servers, and hooks. For each, write down the exact command, the folder it starts in, the user, and the environment. The starting folder matters because relative paths, search paths, and module paths all depend on it.

## 2. Watch each one load the value

- Run the real command in its real folder and see which file it opens, for example `cd <its folder> && strace -f -e trace=openat <its command>` on Linux. On macOS use `fs_usage`. Anywhere, you can have the program print the full path it resolved.
- Opening a file is not using it. A program can fail to parse a file and fall back to a default, so confirm the value or version it ended up with as well.
- If a program writes to live data or spends money, trace a run that is already authorized, or point it at a scratch database with no live credentials while keeping its real folder. A timeout is not a safe way to stop a job that writes.
- These do not count as proof: importing the module in a one-liner, running a copy from a temp folder, or a dry-run flag you assume exists.
- If you cannot observe a program safely, list it as not verified.

## 3. Choose one home and move everyone

- Pick the place that owns the subject and that every program can reach. An archive, a scratch copy, or a file found only from one folder is not a home.
- Put the path in one shared loader, worked out from the loader's own location and not from the starting folder. Every program that can import it does. For one in another language, generate its copy from the home, or have it ask a command for the value. Do not repeat the path in each script.
- Delete the other copies, the fallback search paths, and the tests that existed only for them. If a copy must be kept, move it out of every search path.
- For a format or schema, also check everything that writes it and the records already stored in the old shape.

## 4. Watch them all again

Run every program once more, with its real command in its real folder, and confirm that it loads the new home and the new value. Report where the single source lives, what you moved or removed, and what each program loaded.
