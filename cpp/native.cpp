#include <Python.h>
#include <memory>
#include "frontier.hpp"

namespace {
using Ref = std::unique_ptr<PyObject, decltype([](PyObject* obj) { Py_DECREF(obj); })>;

// Restore the thread state even when the solver throws.
struct ReleaseGIL {
    PyThreadState* state = PyEval_SaveThread();
    ~ReleaseGIL() { PyEval_RestoreThread(state); }
};

template<class T, class Convert>
Ref to_tuple(const std::vector<T>& values, Convert convert) {
    Ref result(PyTuple_New(values.size()));
    if (!result) return nullptr;
    for (size_t i = 0; i < values.size(); ++i) {
        PyObject* item = convert(values[i]);
        if (!item) return nullptr;
        PyTuple_SET_ITEM(result.get(), i, item);  // steals the new reference
    }
    return result;
}

template<class M>
PyObject* solve_masks(unsigned width, PyObject* masks, bool with_edges) {
    // Use public CPython integer operations, independent of byte order and digit layout.
    Ref shift(PyLong_FromLong(64));
    if (!shift) return nullptr;
    std::vector<M> rows(PyTuple_GET_SIZE(masks));
    for (size_t i = 0; i < rows.size(); ++i) {
        PyObject* value = PyTuple_GET_ITEM(masks, i);
        if (!PyLong_CheckExact(value)) {
            PyErr_SetString(PyExc_TypeError, "expected integer row masks");
            return nullptr;
        }
        if constexpr (std::is_same_v<M, Word>) {
            rows[i] = PyLong_AsUnsignedLongLong(value);
        } else {
            Ref high(PyNumber_Rshift(value, shift.get()));
            if (!high) return nullptr;
            Wide hi = PyLong_AsUnsignedLongLong(high.get());
            if (PyErr_Occurred()) return nullptr;
            rows[i] = (hi << 64) | PyLong_AsUnsignedLongLongMask(value);
        }
        if (PyErr_Occurred()) return nullptr;
    }

    std::vector<M> nodes;
    std::vector<Edge> edges;
    {
        ReleaseGIL unlocked;
        auto run = [&](auto extent) {
            Context<M, decltype(extent)> context(width, rows);
            nodes = frontier(context);
            if (with_edges) edges = covers(context, nodes);
        };
        if (rows.size() <= 64) run(Word{});
        else run(Blocks{});
    }
    if (PyErr_CheckSignals() < 0) return nullptr;

    auto intents = to_tuple(nodes, [&](M mask) -> PyObject* {
        Ref low(PyLong_FromUnsignedLongLong(Word(mask)));
        if constexpr (std::is_same_v<M, Wide>) {
            if (!low) return nullptr;
            Ref high(PyLong_FromUnsignedLongLong(Word(mask >> 64)));
            if (!high) return nullptr;
            Ref upper(PyNumber_Lshift(high.get(), shift.get()));
            if (!upper) return nullptr;
            return PyNumber_Or(upper.get(), low.get());
        }
        return low.release();
    });
    if (!intents || !with_edges) return intents.release();
    auto links = to_tuple(edges, [](Edge e) { return Py_BuildValue("(II)", e.first, e.second); });
    if (!links) return nullptr;
    return PyTuple_Pack(2, intents.get(), links.get());
}

PyObject* solve(PyObject*, PyObject* args) try {
    int width, with_edges;
    PyObject* masks;
    if (!PyArg_ParseTuple(args, "iO!p:solve", &width, &PyTuple_Type, &masks, &with_edges))
        return nullptr;
    if (width < 0 || width > 128 || PyTuple_GET_SIZE(masks) > 1'000'000)
        throw std::length_error("unsupported context dimensions");
    if (width <= 64) return solve_masks<Word>(width, masks, with_edges);
    return solve_masks<Wide>(width, masks, with_edges);
} catch (const std::bad_alloc&) {
    return PyErr_NoMemory();
} catch (const std::invalid_argument& e) {
    PyErr_SetString(PyExc_ValueError, e.what());
    return nullptr;
} catch (const std::length_error& e) {
    PyErr_SetString(PyExc_ValueError, e.what());
    return nullptr;
} catch (const std::exception& e) {
    PyErr_SetString(PyExc_RuntimeError, e.what());
    return nullptr;
} catch (...) {
    PyErr_SetString(PyExc_RuntimeError, "unknown VibeFCA error");
    return nullptr;
}

PyMethodDef methods[] = {
    {"solve", solve, METH_VARARGS, "Enumerate packed intents and optionally their covers."},
    {nullptr, nullptr, 0, nullptr}
};
PyModuleDef_Slot slots[] = {{0, nullptr}};
PyModuleDef module = {PyModuleDef_HEAD_INIT, "_native", nullptr, 0, methods, slots};
}  // namespace

PyMODINIT_FUNC PyInit__native() { return PyModuleDef_Init(&module); }
