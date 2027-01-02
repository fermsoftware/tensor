#include <Python.h>

#include <stdexcept>
#include <string>

static std::string
repeat_text(const std::string &text, int count)
{
    if (count < 0)
        throw std::invalid_argument("count must not be negative");

    std::string result;
    for (int i = 0; i < count; i++)
        result += text;
    return result;
}

static PyObject *
repeat(PyObject *self, PyObject *args)
{
    const char *text;
    int count;

    if (!PyArg_ParseTuple(args, "si", &text, &count))
        return NULL;

    try {
        return PyUnicode_FromString(repeat_text(text, count).c_str());
    }
    catch (const std::invalid_argument &e) {
        PyErr_SetString(PyExc_ValueError, e.what());
        return NULL;
    }
}

static PyMethodDef methods[] = {
    {"repeat", repeat, METH_VARARGS, "Repeat a text."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_text", NULL, 0, methods
};

PyMODINIT_FUNC
PyInit__text(void)
{
    return PyModuleDef_Init(&module);
}
