# Reimplement GNU find

We are replacing a shell utility on a minimal system that will only have Python. Write `/app/myfind.py`, a Python 3 program (standard library only) that behaves exactly like this machine's GNU `find` 4.9.0. It is run as `python3 /app/myfind.py ARGS...` with the same arguments you would give `find`.

It will be tested on many `find` command lines over a directory tree containing regular files (some empty, some large and sparse), directories (some empty), hard links, symbolic links (to files, to directories, broken, and in loops), named pipes, sockets, and names containing spaces, glob characters, backslashes and non-ASCII characters. For every command, its standard output must be byte-for-byte identical to `find`'s and its exit status must match. Standard error is not compared.

The tested command lines use only the following:

- **Options before the starting points:** `-P`, `-L`
- **Starting points:** zero or more paths, which may be files, directories, symbolic links, nonexistent, or end in one or more slashes
- **Global options:** `-maxdepth`, `-mindepth`, `-depth`
- **Tests:** `-name`, `-iname`, `-path`, `-ipath`, `-type` (including comma-separated lists), `-xtype`, `-empty`, `-size` (with or without a `c`, `w`, `b`, `k`, `M` or `G` suffix), `-perm` (octal modes, with or without a `-` or `/` prefix), `-newer`, `-links`, `-true`, `-false`
- **Operators:** `( )`, `!`, `-not`, `-a`, `-and`, `-o`, `-or`, and juxtaposition
- **Actions:** `-print`, `-print0`, `-prune`, `-quit`, `-exec COMMAND ;` and `-exec COMMAND {} +`, and `-printf` using the directives `%p %f %h %P %H %s %d %m %M %y %Y %l %%`, `%T@` and `%Tk` for `k` in `Y m d H M S`, flags, field widths and precisions (for example `%-20f` or `%.4f`), and the escapes `\n \t \\ \0`

The real `find` is installed for you to experiment with, and its manual is in `/app/docs/find.1.txt`. Your program must not run, wrap or copy `find` (it will not be available when your program is tested). This environment has no internet access.
