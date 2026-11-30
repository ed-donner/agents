---
title: "The Ubuntu Command Line"
subtitle: "A self study guide for Python courses using Cursor and uv"
lang: en-US
---

# How to use this guide

This guide assumes that you have never used a command line. Work through the parts in order, type the examples yourself, and complete the exercises before checking the answers. The commands use Bash, the shell normally supplied with Ubuntu. Your prompt, user name, colors, file order, and some output may differ from the examples.

You will learn to navigate files, read text, organize a project, recognize common errors, and understand how the terminal fits into Python work in Cursor. You do not need to memorize every command. By the end, you should be able to look up a command, understand what it will affect, and check the result.

**Practice safely.** You will create a new practice directory in Part 1. Unless an exercise explicitly says otherwise, run its commands there. Commands that remove or overwrite files can cause data loss, so stop and check the path before you run one.

**Reading the examples.** Text in a command block is what you type, unless the example labels it as output. In a transcript that includes a prompt such as `student@ubuntu:~$`, do not type the prompt or the `$`. Press **Enter** after each command. Replace descriptive example names with your own only when the text tells you to do so.

**Guide map.** Part 1 introduces the terminal. Part 2 covers files, paths, and navigation. Part 3 teaches file management. Part 4 explains permissions, practical tools, cloud storage, and the course's Python environment. Part 5 provides additional labs, exercises, an answer key, a quick reference, and a glossary.

## Contents

1. [Introduction](#part-1-introduction)
2. [Files directories and navigation](#part-2-files-directories-and-navigation)
3. [Creating moving copying and deleting](#part-3-creating-moving-copying-and-deleting)
4. [Advanced topics for beginners](#part-4-advanced-topics-for-beginners)
5. [More examples and exercises](#part-5-more-examples-and-exercises)

The answer keys, quick reference, and glossary are in Part 5.

# Part 1 Introduction

## 1.1 What is a command line?

A command line is a text-based way to give instructions to your computer. You type a command, press Enter, and a program or the shell carries out the instruction. Many commands display a result; others succeed silently. You can use the mouse and graphical applications alongside the command line: they operate on the same underlying files.

Three terms are useful:

- The **terminal** is the window or panel where you type and see text.
- The **shell** is the program in the terminal that reads your input and interprets commands. On a typical Ubuntu installation, the default shell is Bash.
- A **command** is an instruction for the shell or a program it starts. Examples include `pwd`, `ls`, and `python3`.

Think of the terminal as the conversation window and the shell as the interpreter. The shell keeps track of information such as the current directory for its own session.

## 1.2 Why use it in a Python course?

The command line can create a project directory, start a Python program, run a tool such as `uv`, and show diagnostic messages. It is particularly useful for following setup instructions because the same commands can be repeated consistently. Cursor provides graphical tools for editing files and notebooks; its integrated terminal lets you run shell commands without leaving the editor.

In this course, use Ubuntu's **Terminal** application during initial environment setup. Afterward, you can use the terminal inside **Cursor** for course work. Both can run the same shell commands and access your local files, but each terminal session has its own current directory and environment.

## 1.3 Open a terminal

On Ubuntu, open the application menu, search for **Terminal**, and open it. On many Ubuntu desktops, **Ctrl+Alt+T** is a shortcut. Desktop settings can change the shortcut.

In Cursor, open a folder for your work, then choose **View > Terminal** or **Terminal > New Terminal**, depending on the version and menu layout. The usual VS Code-style shortcut is **Ctrl+backtick** (the backtick key), though keyboard layout and custom shortcuts can change it. A newly opened integrated terminal often starts in the opened project folder, but settings can change that. Use `pwd` to check.

Opening a second terminal does not automatically put it in the first terminal's directory. A terminal inside Cursor is also separate from a notebook cell: a notebook normally expects Python code, while the terminal expects shell commands. A notebook may offer special ways to invoke shell commands, but they are not needed for this guide.

## 1.4 Read the prompt and enter a command

A typical Bash prompt looks like this:

```text
student@ubuntu:~$
```

Here `student` is an example user name, `ubuntu` is the computer name, and `~` represents that user's home directory. The `$` usually marks a regular user's prompt. Your prompt may look different; for example, it may show a project name or an active Python environment.

Type the following and press Enter:

```bash
pwd
```

You might see `/home/student`. That is output from the command, not another command to type. When the prompt returns, the shell is ready for another instruction. If no output appears after some commands, that can mean the command succeeded; check its result with another command.

## 1.5 Commands, arguments, and options

Consider this example:

```bash
ls -l Documents
```

- `ls` is the command. It lists directory contents.
- `-l` is an **option**, or flag, asking for a longer listing.
- `Documents` is an **argument** naming the directory to list.
- Spaces separate these pieces. Uppercase and lowercase usually matter.

Many commands support long options beginning with two hyphens, such as `--help`. The placement and meaning of options depend on the command. When a guide uses words like “source” and “destination,” it is describing the roles of arguments; those words are not necessarily text to type.

## 1.6 Create a safe practice area

Run each command below separately. The first creates a new, empty directory in your home directory. The second enters it. The third confirms where you are.

```bash
mkdir "$HOME/command-line-practice"
cd "$HOME/command-line-practice"
pwd
```

`$HOME` expands to your home directory. The double quotes make the complete path one argument, even if part of it contains a space. You will learn the details below.

**If the first command says “File exists,” do not assume the existing directory is empty.** Choose a different new name, such as `command-line-practice-2`, in both commands. Use that new name whenever the guide refers to the practice directory. If you see another error, stop and investigate it before continuing.

When a new terminal session opens later, return to the practice directory with the `cd` command above, adjusted if you chose a different name. The examples and answer key assume that you do not rename or remove the practice directory during the guide.

## 1.7 Helpful terminal controls

- **Up Arrow / Down Arrow:** move through commands previously entered in that shell. Edit a recalled command before running it.
- **Tab:** ask the shell to complete a partly typed command or path. If several names match, pressing Tab again often shows choices. Read the completed text before pressing Enter.
- **Ctrl+C:** interrupt a foreground command or cancel the current input. In a terminal it normally does not mean “copy.” If an action was partly completed, interruption may not undo the changes.
- **Ctrl+L:** clear the visible terminal display in Bash. This does not delete files or erase command history.
- **Copy and paste:** use the terminal's menu or right-click menu if the usual graphical shortcuts do not work. Many terminals use Ctrl+Shift+C and Ctrl+Shift+V, but shortcuts vary.

If a command appears to be waiting, it may be displaying a long document or asking for input. Later you will see how to quit the `less` viewer with `q`. Do not repeatedly paste commands when you are unsure what the program is waiting for.

Commands you type may be stored in shell history. Avoid typing passwords or API keys directly into commands, and check terminal output for private information before sharing it.

### Check your understanding

1. What is the difference between a terminal and a shell?
2. If you open another terminal, should you assume it is in the same directory as the first one?
3. In `ls -l Documents`, which part is the command, which is an option, and which is the directory argument?

# Part 2 Files directories and navigation

## 2.1 Files and directories

A **file** is a named item that contains data. Examples include a Python script, a notebook, an image, and a text document. A **directory**, often called a folder, is a named location that can contain files and other directories. A directory inside another directory is a **subdirectory**; the containing directory is its **parent**.

You might organize course material like this:

```text
home directory
└── command-line-practice
    ├── notes.txt
    └── lessons
        └── introduction.py
```

This is an illustration, not a set of commands. Your practice directory starts empty; you will create items as you work. A directory's name can be the same as a file name only in different parent directories. The same name in different locations can refer to different items.

## 2.2 The current working directory and pwd

Each shell has a **current working directory**: the directory used as the starting point for relative paths. Run:

```bash
pwd
```

`pwd` stands for “print working directory.” You might see:

```text
/home/student/command-line-practice
```

The output is an **absolute path**, a location starting at the filesystem root, `/`. On your computer, the user-name portion will usually differ. Running `pwd` does not change directories.

## 2.3 List a directory with ls

`ls` lists names in the current directory:

```bash
ls
```

Your new practice directory may appear empty. That is expected; `ls` normally omits names that begin with a dot, which you will learn about later.

To list another directory without moving into it:

```bash
ls "$HOME"
```

To see a longer listing of the current directory:

```bash
ls -l
```

The long form includes a type and permission string, owner and group, size, modification time, and name. We will interpret permissions in Part 4. Combine options as `ls -lh` to request more readable size units, or use `ls -l -h`. Directories and files may be colored differently, depending on your terminal settings; color is a visual aid, not part of a file's name.

`ls` shows a listing; it does not open a file and does not change the current directory. The order, date format, and exact details in a listing can vary.

## 2.4 Create and read a small text file

First verify that you are in your newly created, empty practice directory with `pwd` and `ls`. Then create a small file:

```bash
printf 'First line\nSecond line\n' > notes.txt
```

`printf` prints formatted text; here each `\n` represents a newline. The `>` redirects that output into `notes.txt`. If the file does not exist, it is created. **If it already exists, `>` replaces its contents**, so use this command only in your new practice directory.

Now run:

```bash
ls
cat notes.txt
```

`cat` prints the file's text to the terminal:

```text
First line
Second line
```

For a longer text file, use a scrollable viewer:

```bash
less notes.txt
```

Inside `less`, use the arrow keys or Page Up / Page Down to move, and press **q** to quit and return to the shell. You can search within `less` by typing `/` followed by a word and pressing Enter; press `n` for the next match. Typing `q` is necessary because `less` is a program running in the terminal, not the shell prompt itself.

Two other useful commands show just a portion of a text file:

```bash
head notes.txt
tail notes.txt
```

By default, `head` shows the first ten lines and `tail` the last ten. With this two-line file, each shows both lines. Use, for example, `head -n 3 notes.txt` to request the first three lines. These tools are for text; printing a binary file such as an image, PDF, or compressed archive may produce unreadable output.

## 2.5 Paths are addresses

A **path** tells a command how to find a file or directory. Linux separates path components with `/`.

An **absolute path** begins at the root:

```text
/home/student/command-line-practice/notes.txt
```

A **relative path** starts from your current working directory:

```text
notes.txt
```

If your current directory is `/home/student/command-line-practice`, both examples can identify the same file. If you change directories, `notes.txt` may refer to a different file or to no file at all. An absolute path does not depend on the shell's current directory.

Several path symbols appear frequently:

| Symbol | Meaning | Example |
|---|---|---|
| `/` | Filesystem root when it begins a path; separator within a path | `/home/student` |
| `~` | Your home directory, when the shell expands it at the beginning of an unquoted path | `~/Documents` |
| `.` | Current directory | `./notes.txt` |
| `..` | Parent of the current directory | `../notes.txt` |

The root directory `/` is the top of the filesystem tree. It is different from your home directory and from the administrator account named `root`. A trailing slash on a directory path, as in `lessons/`, is often used for clarity.

## 2.6 Change directories with cd

From the practice directory, make a subdirectory and enter it:

```bash
mkdir lessons
cd lessons
pwd
```

The `cd` command changes the shell's current directory. The output of `pwd` should now end with `/command-line-practice/lessons`.

Go up one level, then confirm:

```bash
cd ..
pwd
```

The space is required: `cd ..` consists of the command `cd` and the argument `..`. To go directly to your home directory, run `cd` with no argument, or `cd ~`. To return to the previous working directory in the same shell, use `cd -`; it also prints the directory it switches to.

From anywhere, you can return to the practice directory using:

```bash
cd "$HOME/command-line-practice"
```

`cd` needs a directory, not an ordinary text file. To read a file, use `cat` or `less`. To show a directory without entering it, use `ls` followed by its path.

## 2.7 Names, spaces, and quotation marks

Linux file names are case-sensitive: `Notes.txt` and `notes.txt` are different names. A space also matters. Without quotes, the shell usually treats spaces as separators between arguments.

Create and enter a directory with a space in its name:

```bash
mkdir "project notes"
cd "project notes"
pwd
cd ..
```

The quotes tell the shell to treat `project notes` as one argument. Another form is `cd project\ notes`, where the backslash escapes the space. For beginners, quoting a complete path is often easier to read.

Single quotes preserve almost all characters literally. Double quotes also keep spaces together but still allow things like `$HOME` to expand. For example, `"$HOME/command-line-practice"` uses the value of `HOME`; `'$HOME/command-line-practice'` would use a literal dollar sign and usually would not find your directory. Similarly, writing `"~/Documents"` generally prevents tilde expansion; use `"$HOME/Documents"` or `~/"Documents"` instead.

Use straight quotation marks when entering commands. Curly quotation marks copied from formatted text are different characters and can cause errors.

## 2.8 Exercise set A

Work in your practice directory. Try each task before reading the answer key.

1. Print your current directory. If necessary, return to the practice directory.
2. List the practice directory. Display the contents of `notes.txt`.
3. Enter `lessons`, print the current directory, then return to its parent.
4. Create a directory named `lab files`, enter it, and return to its parent.
5. Explain why `cd lab files` is not equivalent to `cd "lab files"`.
6. From the practice directory, display `notes.txt` using both `notes.txt` and `./notes.txt`. What do the two paths refer to?

# Part 3 Creating moving copying and deleting

Before starting, run `pwd`. If needed, return to your practice directory. The examples below build on the files and directories you created in Parts 1 and 2.

## 3.1 Create directories with mkdir

Use `mkdir` followed by a new directory name:

```bash
mkdir exercises
ls
```

To create several missing levels of a path at once, use `-p`:

```bash
mkdir -p projects/unit1/data
ls projects
ls projects/unit1
```

This creates `projects`, `unit1` inside it, and `data` inside that. With `-p`, existing directory components are accepted rather than treated as an error. That convenience also means `mkdir -p` is not a way to prove that a folder is new and empty.

## 3.2 Create or update a file with touch

In the practice directory, try:

```bash
touch empty.txt
ls -l empty.txt
```

If `empty.txt` did not exist, `touch` creates an empty file. If it already existed, `touch` normally updates its timestamps without erasing its content. To create a file with text, you can use `printf` with redirection as shown in Part 2, or use an editor such as Cursor. Do not use `>` on an existing file unless you intend to replace its contents.

## 3.3 Copy files with cp

The general order is **source, then destination**:

```text
cp [options] source destination
```

The brackets above are a documentation convention meaning that options are optional; do not type the brackets. Here is a concrete example. Make sure you are in the practice directory:

```bash
cp -i notes.txt notes-copy.txt
ls
cat notes-copy.txt
```

This creates a separate file named `notes-copy.txt` containing the text from `notes.txt`. The `-i` option requests a prompt before overwriting an existing destination. Read the prompt; answer `y` and press Enter only when you really intend to replace the destination. Otherwise answer `n`.

To copy a file into a directory, first create the directory:

```bash
mkdir backups
cp -i notes.txt backups/
ls backups
```

The original remains in place, and the copy is named `backups/notes.txt`. To copy a directory and its contents, use the recursive option:

```bash
cp -ri lessons backups/
```

`-r` means to copy through the source directory and its contents; `-i` asks before overwriting destination files. If a destination directory already exists, the exact resulting nesting depends on the paths you supplied. Inspect both source and destination before copying, especially if you run a recursive command more than once.

`cp` and `mv` can overwrite existing destinations without `-i`. Even with `-i`, verify the entire command and answer prompts deliberately. Behavior around prompts and options can vary across systems; these examples target Ubuntu's usual GNU utilities.

## 3.4 Move and rename with mv

To rename a file in the same directory:

```bash
mv -i notes-copy.txt renamed-notes.txt
ls
```

The original name disappears and the file is available under the new name. To move it into another directory:

```bash
mv -i renamed-notes.txt exercises/
ls exercises
```

Again, the order is source first, destination second. `-i` requests a prompt before replacing an existing destination. A move can also cross filesystems, in which case the system may copy and then remove the source. Do not assume an interrupted move is automatically undone; check both locations.

## 3.5 Delete files and empty directories

**Check the path before deleting.** In ordinary Ubuntu shell use, `rm` removes directory entries directly rather than sending them to the graphical Trash. Recovery is not guaranteed, and deleting inside a synchronized folder can affect the cloud copy.

Use `rm -i` to ask before removing a file:

```bash
rm -i empty.txt
```

At the prompt, answer `y` and press Enter if you intend to delete that practice file; otherwise answer `n`. Confirm with `ls`.

`rmdir` removes an **empty** directory:

```bash
mkdir empty-folder
rmdir empty-folder
```

If the directory is not empty, `rmdir` refuses to remove it. This is a useful safeguard.

To practice removing a directory that contains files, first create a disposable example:

```bash
mkdir disposable
touch disposable/example.txt
ls -la disposable
```

After confirming that `disposable` contains only the practice item, run:

```bash
rm -ri disposable
```

`-r` requests recursive removal, and `-i` asks for confirmation. You may be asked both whether to descend into the directory and whether to remove its contents and the directory itself. Read each prompt and answer deliberately.

**Use extra care with `-r`, wildcards, and `-f`.** Recursive removal can remove everything beneath a directory; `-f` suppresses ordinary prompts and ignores some errors. A misspelled path or an extra space can change what is selected. Avoid combining force with recursive deletion while learning. A copy or backup should be verified before deleting the original.

## 3.6 File extensions

An **extension** is the ending of a filename, commonly starting with a period. It often tells people and applications what kind of content to expect:

| Name | Common meaning |
|---|---|
| `analysis.py` | Python source code |
| `lesson.ipynb` | Jupyter notebook, stored as structured JSON |
| `notes.txt` | Plain text |
| `data.csv` | Comma-separated tabular data |
| `README.md` | Text written in Markdown |
| `pyproject.toml` | Python project configuration in TOML format |
| `settings.json` | Structured JSON data |
| `archive.zip` | Compressed archive |

An extension is a convention, not proof of a file's contents. Renaming `report.txt` to `report.pdf` does not convert its contents into a PDF. Linux does not require a file to have an extension, and a file can have more than one, as in `archive.tar.gz`.

Names such as `.env` and `.venv` begin with a dot. That dot commonly makes them hidden in ordinary listings; it does not make them safe to share. You will learn about these in Part 4. A directory can have a dot in its name too: `.venv` is usually a directory, not a file.

## 3.7 Exercise set B

Start in the practice directory.

1. Create `week1` with a child directory named `data`. List the child through its parent.
2. Create an empty file named `week1/data/sample.csv`, and confirm it exists.
3. Copy `notes.txt` into `week1` while requesting an overwrite prompt.
4. Rename the copied file to `week1/study-notes.txt`.
5. Make another copy of `week1/study-notes.txt` inside `week1/data`, keeping the same name.
6. Remove the copy inside `data` with a confirmation prompt. Is the copy in `week1` still there?
7. Create an empty directory called `to-remove` and remove it with a command that refuses to remove nonempty directories.

# Part 4 Advanced topics for beginners

“Advanced” here means ideas that become useful as soon as you work with a real project. You can revisit these sections as needed.

## 4.1 Hidden files and directories

On Linux, a name beginning with `.` is conventionally hidden from an ordinary `ls` listing. Hidden does not mean encrypted, protected, or unimportant.

Create one harmless example in your practice directory:

```bash
touch .practice-note
ls
ls -a
```

`ls -a` shows all names, including hidden names and the special entries `.` and `..`. Use `ls -la` to combine hidden names with a long listing. In Ubuntu's Files application, **Ctrl+H** commonly toggles hidden items.

In a Python project you may encounter:

- `.venv/`: commonly the project's local virtual environment directory, managed according to the project's setup.
- `.env`: often a configuration file; it may contain API keys or other secrets. Its exact use depends on the project.
- `.gitignore`: instructions to Git about which untracked paths to ignore. It is not a general access control mechanism and does not automatically protect data that is already tracked or shared.
- `.git/`: internal data for a Git repository, if the directory is a repository.

Do not delete unfamiliar hidden items merely because they are hidden. Do not display, paste, upload, or share a real `.env` file without first checking whether it contains secrets.

## 4.2 Understanding permissions with ls -l

Linux tracks permissions for a file or directory's **owner**, its **group**, and **others**. In your practice directory, run:

```bash
ls -l notes.txt
```

A listing might begin like this:

```text
-rw-r--r-- 1 student student 23 Nov 28 09:00 notes.txt
```

The names, size, and date shown are examples. Read the first ten characters as follows:

| Portion | Example | Meaning |
|---|---|---|
| First character | `-` | Ordinary file; `d` would indicate a directory and `l` a symbolic link |
| Next three | `rw-` | Owner can read and write |
| Next three | `r--` | Group can read |
| Final three | `r--` | Others can read |

You may also see a **symbolic link**, a name that points to another path. In a long listing, its type character is `l` and its display may include `name -> target`. A link is not necessarily a separate copy of the target, and it can stop working if the target moves. Check what a link points to before performing operations that might follow it.

For an ordinary file, `r` means read, `w` means write, and `x` means execute as a program. A dash means that permission is not granted in that position. Other access controls, ownership, and system rules can also affect access.

For a directory, permissions have different practical meanings: `r` permits listing names; `x` permits searching or traversing the directory when a name is known; and `w` together with the necessary search permissions permits adding, removing, or renaming entries, subject to other restrictions. Deleting a file generally depends on permissions for its parent directory, not just the file's write bit. Avoid assuming you can delete a file merely because its individual permissions allow writing.

To see the directory's own permissions instead of listing its contents:

```bash
ls -ld lessons
```

## 4.3 Change permissions carefully with chmod

`chmod` changes permission bits. Use a disposable practice file:

```bash
touch permission-demo
ls -l permission-demo
chmod u+x permission-demo
ls -l permission-demo
chmod u-x permission-demo
```

`u` means user or owner, `+x` adds the execute bit, and `-x` removes it. This example only demonstrates changing a permission; it does not make an empty file into a useful program. Inspect a script before making it executable or running it.

You may also see numeric modes. For example, `chmod 600 private-example.txt` gives the owner read and write permissions and removes the group and others' ordinary permission bits. The digits represent owner, group, and others; add 4 for read, 2 for write, and 1 for execute. Thus `6` means read plus write, `5` means read plus execute, and `0` means none. Numeric modes set the indicated bits rather than merely adding one bit.

Permissions are not a complete privacy guarantee: administrators, backups, applications with access, and other mechanisms may still matter. Do not apply broad recursive permission changes or `chmod 777` as a generic fix. Python source files normally do not need an execute bit when run by an interpreter, for example `python3 script.py`. A directory usually needs appropriate execute/search permission to access items within it.

## 4.4 Input output and redirection

Many commands read input and write output as text. The shell's redirection operators decide where output goes:

```bash
printf 'Python practice\n' > topic.txt
printf 'Read the instructions\n' >> topic.txt
cat topic.txt
```

`>` creates a file or replaces its existing contents. `>>` creates a file if needed or appends to it. Because the shell opens a `>` destination before the command finishes, redirecting a file's output back into the same file can destroy the contents. For example, do not attempt to “save” a file with `cat notes.txt > notes.txt`.

The vertical bar, `|`, is a **pipe**. It sends the output of one command to the input of another:

```bash
ls -la | less
```

Here `ls -la` makes a listing and `less` displays it a page at a time. Press `q` to leave `less`. Redirection and pipes are interpreted by the shell; they are not ordinary file names.

## 4.5 Search for text and files

`grep` searches lines of text. From the practice directory, using `topic.txt` created above:

```bash
grep -n -i 'python' topic.txt
```

`-n` includes line numbers; `-i` ignores case. The example should show line 1 containing “Python practice.” If no line matches, `grep` normally prints nothing and returns a status indicating no match; that alone does not mean a file is damaged. Quote a search phrase containing spaces.

To find files by name beneath the current directory:

```bash
find . -type f -name '*.txt'
```

The first `.` means “start here”; `-type f` limits results to ordinary files; `-name` tests the name. Quote `'*.txt'` so the shell passes the pattern to `find` instead of expanding it first. The search can include hidden directories and their contents, including a `.venv`, so start in a small, appropriate directory. `find` can report permission errors for places it cannot read.

## 4.6 Wildcards and tab completion

In Bash, an unquoted `*` can match zero or more characters in file names. From your practice directory, compare:

```bash
ls *.txt
ls "*.txt"
```

The first is expanded by the shell to matching visible names before `ls` runs. The second asks for a literal file named `*.txt`, which you probably do not have. By default, shell filename patterns such as `*` do not match names beginning with a dot unless the pattern starts with a dot. If no names match, Bash normally leaves the pattern unchanged and `ls` may report that no such file exists; shell settings can alter this behavior.

Before using a wildcard with a command that changes or deletes data, use a harmless listing to inspect what would match. Do not assume a wildcard selects only one file or automatically includes hidden files.

## 4.7 Get help and read errors

Many programs offer brief help:

```bash
ls --help
```

Manual pages provide more detail:

```bash
man cp
```

Use the arrow keys or `/` to search and press `q` to quit. Some commands, including Bash built-ins such as `cd`, are documented through Bash's help:

```bash
help cd
```

Error messages are clues. Read the entire message and the filename it mentions. A successful command may display nothing, while an error often returns you to the prompt. Most commands use an exit status of zero for success and a nonzero status for some kind of failure, though particular tools may use nonzero statuses for other conditions such as `grep` finding no match.

Immediately after a command, `echo $?` shows that command's exit status. Running another command first changes which status you are inspecting. This is a useful diagnostic, not something you need after every command.

## 4.8 Administrators and sudo

Most course work should be done as your normal user. `sudo` runs an authorized command with elevated privileges, often as the administrator, and may ask for your account password. When you type a password at a terminal prompt, the cursor usually does not move and no characters or asterisks appear. Type it carefully and press Enter.

Elevated privileges can affect system files and bypass normal safeguards. Do not put `sudo` in front of a command just because it failed; first understand the error and follow the course's setup instructions. Creating or installing project files with elevated privileges can leave them owned by the administrator and make ordinary editing harder.

Do not paste commands you do not understand from an untrusted source. Review commands suggested by an assistant or found on the web, especially commands that download and execute code, delete files, or request administrator privileges.

## 4.9 The course project, uv, and Python environments

A **Python interpreter** runs Python code. A **virtual environment** is an isolated location containing a Python interpreter and project-specific packages. A common project layout looks like this:

```text
course-project/
├── .venv/
├── notebooks/
├── src/
├── pyproject.toml
└── uv.lock
```

This is an illustration; your course may use different names or structure. `pyproject.toml` and `uv.lock` are project configuration and dependency information when the project uses them. A `.venv` folder is a common default, not a guarantee. Follow the specific course setup rather than creating or replacing an environment merely to match the illustration.

Once `uv` is installed, this checks whether the shell can find it and prints its version:

```bash
uv --version
```

If the shell says `uv: command not found`, check the setup instructions and whether the terminal needs to be reopened. An installed program may not be on the shell's `PATH`, the list of directories searched for commands.

When you are in the **actual course project directory**, and the course uses a `uv` project, you can ask `uv` to run a Python command in its project environment:

```bash
uv run python --version
uv run python -c 'import sys; print(sys.executable)'
```

The second command prints the interpreter path. In a typical local project, it may end in `.venv/bin/python`, but the exact location can vary. `uv run` may create or update the project environment, update the lockfile, or download dependencies when needed. Follow the course instructions if the project is not ready or your connection is limited. Do not run these commands expecting them to create the course project from scratch.

An alternative, when your course has already created `.venv` in the current project directory, is to activate it in the current Bash terminal:

```bash
source .venv/bin/activate
python --version
deactivate
```

Activation adjusts the current shell's environment, commonly including `PATH`; it may also change the prompt. `deactivate` reverses activation in that shell. It does not delete the environment. Activation is optional for commands run through `uv run`. The path above is the usual Bash activation script on Linux; do not assume it exists in every project.

To see what command the current shell would find, use:

```bash
command -v python
command -v python3
```

These commands may show different paths, or no path if a name is not available. On Ubuntu, `python3` may refer to the system interpreter; an unactivated `python` may be absent or refer somewhere else. Do not assume either one is the course environment.

### Cursor notebooks have their own kernel

A notebook runs Python code in a **kernel**, a separate process. Activating a virtual environment in one terminal does not by itself guarantee that the notebook's selected kernel uses that environment. In Cursor, use the notebook's kernel selector and follow the course's setup instructions. Then run this **Python code in a notebook cell**, not at the shell prompt:

```python
import sys
print(sys.executable)
```

Compare the interpreter path with the one reported by the intended project environment. A difference is a useful clue when an import works in the terminal but fails in the notebook. Exact paths can contain links or differ by configuration, so consult the course setup if the relationship is unclear.

The shell's current directory and a notebook kernel's working directory can differ. In a notebook, the following Python code shows the kernel's current working directory:

```python
import os
print(os.getcwd())
```

Relative data paths in code are generally resolved from the program's working directory, not automatically from wherever you expected the file to be. Check both the path and the working directory before moving files.

### Running a Python file

If your course tells you to run an existing script, change to the project directory specified by the course and use the instructed command. For a `uv` project, a common form is:

```text
uv run python path/to/script.py
```

Here `path/to/script.py` is an example placeholder. Replace it with the actual path supplied by the course; do not type the placeholder literally. The script's path and any relative paths it uses are interpreted in context, so check `pwd` first. Running a notebook typically means opening the `.ipynb` file in Cursor and running its cells with the intended kernel.

## 4.10 Local files and cloud storage

Your home directory is normally on your computer's local filesystem. Google Drive and similar services store data in a remote account. A file visible in a web browser is not automatically a file that a local terminal can open: the terminal needs a usable local path or a filesystem interface supplied by your setup.

Common arrangements include:

1. **Browser only.** A file appears at a Google Drive web address. Download or export the file to a local directory before using a local command on it. A Google Docs document may need to be exported to an appropriate file format first.
2. **A local synchronization folder.** A separately installed synchronization tool may keep local files and cloud files in sync. Its location, offline behavior, and conflict rules depend on the tool. Use its actual local path.
3. **A desktop connection to remote files.** Ubuntu's Online Accounts and Files integration may present remote files in the graphical file manager. Depending on the provider and mounting method, that view may use a virtual or remote filesystem and may not work like an ordinary local path for every command or development tool. Do not assume a Google Drive web URL or a file-manager URI can be passed to `cd`.

For course work, a straightforward approach is to keep the active project in a normal local directory, follow the course's backup or version-control instructions, and deliberately copy or upload the files you are supposed to submit. If using synchronization, verify that it has finished, understand which changes and deletions sync in both directions, and watch for conflicts when the same file is edited in two places. A synchronized copy is not automatically an independent backup.

Do not assume that a virtual environment should be copied into cloud storage or committed to a repository. Environments can be large and platform-specific; project configuration and lockfiles are commonly used to recreate them. Follow the course's requirements for source files, notebooks, and data. Treat `.env` files, API keys, and private datasets as sensitive: avoid uploading or sharing them unless explicitly authorized and appropriate.

## 4.11 Common errors and how to investigate

| Message or symptom | What to check |
|---|---|
| `command not found` | Check spelling, capitalization, whether the software is installed, and whether the terminal's `PATH` can find it. Reopen the terminal if setup instructions say to do so. |
| `No such file or directory` | Run `pwd` and `ls`. Check the path, spelling, capitalization, and whether a name with spaces needs quotes. |
| `Not a directory` | The path may identify a file, or a path component may not be a directory. Inspect it with `ls -l`. |
| `Is a directory` | A command expecting a file received a directory. Check which argument you supplied. |
| `File exists` from `mkdir` | The name is already in use. Inspect it; do not assume it is an empty practice directory. Choose a new name if appropriate. |
| `Permission denied` | Check which user and directory are involved with `ls -l` or `ls -ld`. You may lack read, write, or directory search permission; do not immediately add `sudo` or change permissions recursively. |
| No output after a command | Many successful commands are quiet. Use `ls`, `pwd`, or another suitable check. `grep` also prints nothing when no line matches. |
| A `>` continuation prompt appears | Bash may be waiting for a closing quote or other unfinished syntax. Press Ctrl+C to cancel the incomplete command, then retype it. This prompt is not the same as output redirection. |
| A command appears stuck in a viewer | Press `q` if you are in `less` or `man`. For an unwanted running command, Ctrl+C usually interrupts it. |
| A Python import works in a terminal but not a notebook | Compare the terminal interpreter and the notebook's selected kernel using `sys.executable`. Check the project and its setup. |
| A data file exists but Python cannot find it | Check the filename and extension, plus the program's current working directory and relative path. |
| A cloud file is visible in a browser but not in the terminal | Confirm that it was downloaded, synchronized, or otherwise mounted with a usable local path. A web URL alone is not a local path. |

## 4.12 Exercise set C

1. Create a hidden practice file named `.scratch-note` and show that an ordinary `ls` omits it while `ls -a` shows it.
2. View the permissions of `notes.txt`. Identify its owner permission triplet.
3. Add the owner's execute bit to `permission-demo`, inspect the result, and remove that bit again.
4. Search `topic.txt` for “python” without regard to case, and display line numbers.
5. Find ordinary `.txt` files beneath your practice directory.
6. Explain why a file shown in a browser's Google Drive page may not be readable by `cat` on your laptop.
7. If an import fails in a notebook but works in your terminal, what two interpreter paths can you compare?

# Part 5 More examples and exercises

## 5.1 Guided lab A Build a small project

This lab combines navigation and file management. Start in the practice directory you created in Part 1. If `project-lab` already exists, stop and choose a fresh name instead of entering an existing directory; use your chosen name for the rest of this lab.

```bash
cd "$HOME/command-line-practice"
pwd
mkdir project-lab
cd project-lab
mkdir -p data output
printf 'name,score\nAna,95\nBen,88\n' > data/scores.csv
cat data/scores.csv
```

The expected file contents are:

```text
name,score
Ana,95
Ben,88
```

You created two subdirectories and wrote a small CSV file into `data`. Now make and rename a copy:

```bash
cp -i data/scores.csv output/scores-backup.csv
mv -i output/scores-backup.csv output/scores-archive.csv
ls -l data output
cat output/scores-archive.csv
```

The original `data/scores.csv` remains, and the copy is now `output/scores-archive.csv`. If asked whether to overwrite something, stop and check why it exists. The `-i` option gives you a chance to decline.

**Try it:** From `project-lab`, enter `data`. Without changing directory, display the archive file using a relative path. Then return to `project-lab`. A possible answer appears below.

## 5.2 Guided lab B Run a tiny Python program

Remain in the new `project-lab` directory. The following creates a small script and runs it using Ubuntu's `python3` command:

```bash
printf 'print("Hello from Python")\n' > hello.py
cat hello.py
python3 hello.py
```

The last command should print `Hello from Python`. `hello.py` is a path to a file; `python3` is the interpreter asked to run it. If `python3` is unavailable, follow your course setup instructions. This example demonstrates a basic interpreter and does not assume it is the `uv` project environment.

To observe which interpreter `python3` selected, run:

```bash
python3 -c 'import sys; print(sys.executable)'
```

In a real course project, use the interpreter or `uv` workflow specified by the course. A terminal session and a notebook kernel can select different interpreters.

## 5.3 Guided lab C Search and count

Still in `project-lab`, create a new practice file:

```bash
printf 'Python notebook\nLinux terminal\npython module\n' > topics.txt
grep -n -i 'python' topics.txt
head -n 2 topics.txt
grep -i 'python' topics.txt | wc -l
```

The search should show lines 1 and 3; `head` should show the first two lines; the final command should print `2`. In the final command, `grep` passes matching lines to `wc -l`, which counts newline-terminated lines. Search first with `grep` alone when you want to see what is being counted.

## 5.4 Independent practice

Return to your practice directory before starting. These tasks build on one another. If a command produces an error, investigate it before continuing. If `independent` already exists, choose another new directory name and substitute it consistently.

1. Print your current directory. Create and enter a new directory named `independent`.
2. Inside `independent`, create nested directories `unit2/data` in one command.
3. Enter `unit2`, print your current directory, then go up two levels to the practice directory.
4. From the practice directory, create `independent/unit2/data/list.txt` containing two lines: `alpha` and `beta`. Display the file.
5. Copy that file to `independent/unit2/backup.txt`, requesting a prompt before overwriting.
6. Rename `backup.txt` to `original-copy.txt` in the same directory, again requesting a prompt.
7. Search the original `list.txt` for the line containing `beta` and show its line number.
8. From the practice directory, find ordinary files whose names end in `.txt` underneath `independent`.
9. Create `independent/.check` and use a command that will display it.
10. Create an empty directory named `independent/empty` and remove it with `rmdir`.
11. Move `original-copy.txt` into `independent/unit2/data`, then remove that moved copy with a confirmation prompt. Confirm that `list.txt` remains.
12. Create `independent/my notes`, enter it using a quoted path, and return to the practice directory.
13. Suppose your working directory is `/home/mira/project/notebooks` and a sibling directory `/home/mira/project/data` exists. What command enters `data` using a relative path? What is the resulting absolute path?
14. In `-rw-r-----`, what can the owner, group, and others do with an ordinary file?
15. A notebook cannot import a package that works in the terminal. Name two checks that can help.
16. You can view a spreadsheet in Google Drive in a browser. What needs to be true before a local Python program can read an exported CSV from it as a local file?

## 5.5 Answer key Introduction and exercise sets A to C

These are sample answers; equivalent commands can also be correct. For commands using the practice directory name, substitute the different name you chose in Part 1 if applicable.

### Part 1

1. A terminal displays the text interface; a shell reads and interprets commands in that interface.
2. No. Each shell session has its own current directory. Run `pwd` in the new terminal.
3. `ls` is the command, `-l` is the option, and `Documents` is the directory argument.

### Exercise set A

1. Run `pwd`. If necessary, run `cd "$HOME/command-line-practice"`, then `pwd` again.
2. Run `ls`, then `cat notes.txt`.
3. Run `cd lessons`, `pwd`, and `cd ..`.
4. Run `mkdir "lab files"`, `cd "lab files"`, then `cd ..`.
5. Without quotes, the shell passes `lab` and `files` as separate arguments. With quotes, it passes one directory name containing a space. Bash's `cd` normally rejects the extra argument.
6. Run `cat notes.txt` and `cat ./notes.txt`. Both refer to `notes.txt` in the current directory.

### Exercise set B

Assuming you start in the practice directory:

```bash
mkdir -p week1/data
ls week1
touch week1/data/sample.csv
ls -l week1/data/sample.csv
cp -i notes.txt week1/
mv -i week1/notes.txt week1/study-notes.txt
cp -i week1/study-notes.txt week1/data/
rm -i week1/data/study-notes.txt
ls week1
mkdir to-remove
rmdir to-remove
```

Answer `y` to the removal prompt only after checking the filename. The file `week1/study-notes.txt` remains because removing the separate copy in `data` does not remove it.

### Exercise set C

1. Use `touch .scratch-note`, followed by `ls` and `ls -a`.
2. Use `ls -l notes.txt`. After the first type character, the next three characters are the owner permissions; the exact bits depend on your system.
3. Use `chmod u+x permission-demo`, `ls -l permission-demo`, then `chmod u-x permission-demo`.
4. Use `grep -n -i 'python' topic.txt`.
5. From the practice directory, use `find . -type f -name '*.txt'`.
6. A browser can display remote content that has no local filesystem path. Download, synchronize, or otherwise expose an appropriate local file first.
7. Compare `sys.executable` from the intended terminal environment with `sys.executable` in the notebook kernel, and check the kernel selection.

## 5.6 Answer key Guided labs and independent practice

### Guided lab A

From `project-lab`:

```bash
cd data
cat ../output/scores-archive.csv
cd ..
```

`..` goes from `data` to `project-lab`; `output/scores-archive.csv` then identifies the archive beneath that parent.

### Independent practice

Start in the practice directory. Adjust `independent` if you selected another new name.

```bash
# 1
pwd
mkdir independent
cd independent

# 2
mkdir -p unit2/data

# 3
cd unit2
pwd
cd ../..

# 4
printf 'alpha\nbeta\n' > independent/unit2/data/list.txt
cat independent/unit2/data/list.txt

# 5 and 6
cp -i independent/unit2/data/list.txt independent/unit2/backup.txt
mv -i independent/unit2/backup.txt independent/unit2/original-copy.txt

# 7 and 8
grep -n 'beta' independent/unit2/data/list.txt
find independent -type f -name '*.txt'

# 9 and 10
touch independent/.check
ls -a independent
mkdir independent/empty
rmdir independent/empty

# 11
mv -i independent/unit2/original-copy.txt independent/unit2/data/
rm -i independent/unit2/data/original-copy.txt
ls independent/unit2/data

# 12
mkdir "independent/my notes"
cd "independent/my notes"
cd ../..
```

In this answer block, lines beginning with `#` are comments for the reader; in Bash they are not executed as commands. For task 11, answer `y` only after confirming the prompt names the intended copy. `list.txt` should remain.

13. Use `cd ../data`. The resulting directory is `/home/mira/project/data`.
14. The owner can read and write; the group can read; others have none of those three ordinary permissions.
15. Compare the notebook kernel's `sys.executable` with the intended terminal environment's interpreter; verify the selected kernel and that the package is installed in the correct environment.
16. The spreadsheet must be exported as a suitable local CSV, or otherwise exposed through a usable filesystem path, and the program must use the correct path and have permission to read it. An ordinary browser URL alone does not supply a local CSV path.

## 5.7 Quick reference

The examples below assume the named files and directories exist where required. `source` and `destination` are placeholders, not literal names to type.

| Command | Purpose |
|---|---|
| `pwd` | Print the current working directory |
| `ls` or `ls -la` | List visible names, or include hidden names and details |
| `cd directory` or `cd ..` | Enter a directory, or go to its parent |
| `cd` or `cd -` | Go home, or return to the previous directory |
| `cat file.txt` | Print a short text file |
| `less file.txt` | View text one screen at a time; press `q` to quit |
| `head -n 3 file.txt` or `tail file.txt` | Show the beginning or end of a text file |
| `mkdir folder` or `mkdir -p a/b` | Create a directory, or create missing parent levels |
| `touch file.txt` | Create an empty file if absent, or update timestamps if present |
| `cp -i source destination` | Copy, prompting before an overwrite |
| `cp -ri source destination` | Copy a directory recursively, prompting before overwriting files |
| `mv -i source destination` | Move or rename, prompting before an overwrite |
| `rm -i file` | Remove a file with a prompt |
| `rmdir folder` | Remove an empty directory |
| `rm -ri folder` | Recursively remove a directory with prompts; check carefully |
| `ls -l file` or `ls -ld folder` | Inspect a file's or directory's details and permissions |
| `chmod u+x file` or `chmod u-x file` | Add or remove the owner's execute permission |
| `grep -n -i 'word' file` | Search text, showing line numbers and ignoring case |
| `find . -type f -name '*.py'` | Find ordinary Python-named files beneath the current directory |
| `man command` or `help cd` | Read a manual page or Bash's help for a built-in |
| `command -v python3` | Show how the shell resolves the command name, if available |

## 5.8 Glossary

- **Absolute path:** a path beginning at `/`, independent of the current working directory.
- **Argument:** a value given to a command, such as a file or directory name.
- **Bash:** a widely used Unix-like shell and Ubuntu's usual default interactive shell.
- **Command:** an instruction interpreted by a shell or run as a program.
- **Current working directory:** the directory used to resolve relative paths for a process.
- **Directory:** a named container for files and other directories; also called a folder.
- **Environment variable:** a named value available to a process, such as `HOME` or `PATH`.
- **Extension:** a conventional filename ending such as `.py` or `.csv`.
- **Flag or option:** an argument that changes how a command behaves, such as `-l`.
- **Kernel:** for a Jupyter notebook, the separate process that runs the notebook's code.
- **Parent directory:** the directory that contains another directory or file.
- **Path:** an address identifying a file or directory.
- **Pipe:** the `|` operator that sends one command's output to another command's input.
- **Prompt:** text displayed by a shell when it is ready for input.
- **Redirection:** sending command input or output somewhere other than its usual source or destination.
- **Relative path:** a path interpreted from a current working directory.
- **Shell:** a program that interprets command-line input.
- **Terminal:** an application or panel that provides a text interface to a shell or another program.
- **Virtual environment:** a project-specific Python environment with an interpreter and packages.
- **Wildcard:** a pattern character such as `*` used to match filenames.

## 5.9 Further reading

These references provide additional detail and may describe features beyond the scope of this introduction:

- [Ubuntu: The Linux command line for beginners](https://documentation.ubuntu.com/desktop/en/latest/tutorial/the-linux-command-line-for-beginners/)
- [GNU Coreutils manual](https://www.gnu.org/software/coreutils/manual/coreutils.html), including `ls`, `cp`, `mv`, `rm`, and `chmod`
- [GNU Bash manual: Quoting](https://www.gnu.org/software/bash/manual/html_node/Quoting.html)
- [VS Code: Terminal basics](https://code.visualstudio.com/docs/terminal/basics); Cursor is based on VS Code, though its interface can differ
- [uv: Working on projects](https://docs.astral.sh/uv/guides/projects/)
- [uv: Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
- [GNOME: Online services and applications](https://help.gnome.org/gnome-help/accounts-which-application.html)
