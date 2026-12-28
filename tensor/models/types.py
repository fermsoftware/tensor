
import enum

from dataclasses import MISSING, fields, is_dataclass
from pathlib import Path
from typing import Iterable, TypeVar, Sequence


TEnum = TypeVar("TEnum", bound=enum.Enum)


class PositiveInt(int):
    """
    A subclass of :class:`int` that ensures the value is a positive integer.
    """

    def __new__(cls, value):
        v = int(value)
        if v < 0:
            raise ValueError(
                "%d is not a positive integer" % (value, )
            )
        return v


class EnumList:
    """
    A callable class that converts a list of string values to a list of enum members.
    """

    def __init__(self, enum_cls: type[TEnum]) -> None:
        self.enum_cls = enum_cls

    @classmethod
    def normalize(cls, value: TEnum | list[TEnum] | tuple[TEnum, ...], default: TEnum) -> TEnum | tuple[TEnum, ...]:
        """
        Normalizes the provided value to a tuple of enum members.

        :param value:
            The value to normalize. It can be a single enum member, a list of enum members, 
            or a tuple of enum members.
        :param default:
            The default enum member to return if the provided value is equal to the default,
            or contains it.

        :return:
            A tuple of enum members.
        """

        if value == default:
            return value

        if isinstance(value, (list, tuple)):
            return default if default in value else tuple(value)

        return (value,)

    def __call__(self, values: Iterable[str]) -> list[TEnum]:
        """
        Converts the provided values to enum members.

        :param values: 
            An iterable of string values to convert.

        :return: 
            A list of enum members.
        """
        return [self.enum_cls(value) for value in values]


class UserPath(Path):
    """
    A subclass of :class:`pathlib.Path` that resolves user paths (e.g., `~`) 
    and returns the absolute path.
    """

    def __new__(cls, *args, **kwargs):
        #: Returns a plain :class:`Path`, because since Python 3.12 the constructor
        #: of a subclass receives the original arguments again.
        return Path(*args, **kwargs).expanduser().resolve()


class classoption:
    """
    A base class for dataclasses that supports initialization from keyword
    arguments, including automatic construction of nested dataclasses from
    dictionaries.

    Usage::

        >>> @dataclass(init=False)
        ... class MyOption(classoption):
        ...     field1: int
        ...     field2: str
        ...     nested: NestedOption

        ... option = MyOption(field1=1, field2="value", nested={"nested_field": "nested_value"})
    """

    def __init__(self, **kwargs):
        for field in fields(self):
            name = field.name
            type_ = field.type
            if name not in kwargs:
                if field.default is not MISSING:
                    value = field.default
                elif field.default_factory is not MISSING:
                    value = field.default_factory()
                else:
                    raise TypeError(
                        "'%s' is a required field for %s" % (name, type(self).__name__)
                    )
            else:
                value = kwargs[name]
                if isinstance(value, dict) and is_dataclass(type_):
                    value = type_(**value)
            setattr(self, name, value)


# A sequence of arguments for any command.
Command = Sequence[str | Path]

# Just like a :class:`Command`, but specifically for git commands.
GitCommand = Command