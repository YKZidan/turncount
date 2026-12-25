"""Builds the compiled part. Everything else about the package is in pyproject.toml.

The code is tuned to the processor it is built on. Set TURNCOUNT_PORTABLE=1 to build a wheel that
also runs on other machines.
"""
import os

from pybind11.setup_helpers import Pybind11Extension, build_ext
from setuptools import setup

flags = ["-O3", "-Wall", "-pthread"]
if os.environ.get("TURNCOUNT_PORTABLE") != "1":
    flags.append("-march=native")

extension = Pybind11Extension(
    "turncount._core",
    ["src/cpp/module.cpp"],
    depends=[f"src/cpp/{name}.hpp" for name in ("settings", "volume", "graph", "solve")],
    cxx_std=17,
    extra_compile_args=flags,
)
setup(ext_modules=[extension], cmdclass={"build_ext": build_ext})
