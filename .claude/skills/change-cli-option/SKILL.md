---
name: change-cli-option
description: Use when adding, renaming, removing or wiring up a command-line option, command or platform flag in tensor/cli/parser.py, or when parse_args fails with "got an unexpected keyword argument" or a missing argument.
---

# Change a CLI option

An option must be changed in several files together. `parse_args()` ends in `cls(**options)`, so an option added only to the parser crashes the command, and one that nothing reads silently does nothing.

## 1. Find where it belongs

| Kind of option | Parser function in `cli/parser.py` | Dataclass in `models/option.py` |
|---|---|---|
| Global | `create_parser` | `BaseOption` |
| One platform | `add_<platform>_options` | `<Platform>Option` |
| One command | `add_<command>_options` | `<Command>Option` |
| Python build setting | `add_build_options` | `PythonOption` |

## 2. Add it to the parser

- Add the argument to the function from the table.
- Convert the value with an enum, `UserPath` or `PositiveInt` where one fits.
- Take project-wide defaults from `tensor/configs/`.

## 3. Add it to the dataclass

- Add the field with a `#:` comment.
- For a `build` command option that compilers need, add the same field to `TargetOption` in `tensor/models/target.py`. Compilers read it as `config.options`.

## 4. Pass it through `parse_args()`

- **Global or command option:** nothing to do; it passes through by name.
- **Platform or Python option:** add a `_pop("<name>")` to that class's constructor call, in the same order as the fields.
- **List option that accepts `all`:** normalise it with `EnumList.normalize`.

## 5. Use the value

- Read platform options from `**kwargs` in the constructor of the compiler or platform class.
- Add compiler flags to `compile_flags` or `link_flags` of every compiler the option applies to.

## 6. Update the README

Change the matching option table in `README.md`.

## 7. Verify

Run the `verify-changes` skill, once with the option and once without it.

## Example

Adding `--march` for Linux:

```python
# tensor/cli/parser.py, in add_linux_options()
linux.add_argument(
    "--march", type=str, default=None, metavar="VALUE", help="Target CPU passed to GCC as -march."
)

# tensor/cli/parser.py, in parse_args()
platform_options = LinuxOption(_pop("sysroot"),
                               _pop("march"))

# tensor/models/option.py, in LinuxOption
#: Target CPU passed to GCC as ``-march``.
march: str | None

# tensor/compilers/gcc.py, in GCCCompiler
def __init__(self, arch: Arch, *args, **kwargs):
    self._march = kwargs.get("march")

    super().__init__(arch, *args, **kwargs)

# tensor/compilers/gcc.py, in GCCCompiler.compile_flags(), before the return
if self._march:
    flags.append(f"-march={self._march}")
```

## Renaming or removing

- Search `tensor/` and `README.md` for both spellings: `--deployment-target` and `deployment_target`.
- Change every place listed in steps 2 to 6.

## Watch out

- `TargetOption` ignores unknown names, so a forgotten field gives no error until something reads it.
- `PositiveInt` accepts 0.
- `NDKClangCompiler` inherits from `GCCCompiler`, so changing the GCC constructor also affects Android.
- These steps do not pass platform options to `get_platform`, so the value never arrives there:

| Platform | Steps |
|---|---|
| Windows | `pack`, `test`, `clean` |
| Linux | `pack`, `test` |
| macOS, iOS | `test` |
