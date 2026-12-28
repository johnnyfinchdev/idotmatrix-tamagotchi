"""Receta p4a para bleak, basada en la del propio bleak pero con versión fija."""
import os
from os.path import join

import sh
from pythonforandroid.recipe import PythonRecipe
from pythonforandroid.toolchain import shprint


class BleakRecipe(PythonRecipe):
    version = "0.22.3"
    url = "https://github.com/hbldh/bleak/archive/refs/tags/v{version}.tar.gz"
    name = "bleak"
    depends = ["pyjnius", "setuptools"]
    call_hostpython_via_targetpython = False

    def prepare_build_dir(self, arch):
        super().prepare_build_dir(arch)
        setup_py = join(self.get_build_dir(arch), "setup.py")
        if not os.path.exists(setup_py):
            with open(join(self.get_recipe_dir(), "fix_setup.py")) as src:
                contents = src.read()
            with open(setup_py, "w") as dst:
                dst.write(contents.replace("[VERSION]", self.version))

    def get_recipe_env(self, arch=None, with_flags_in_cc=True):
        env = super().get_recipe_env(arch, with_flags_in_cc)
        env["PYJNIUS_PACKAGES"] = self.ctx.get_site_packages_dir(arch)
        return env

    def postbuild_arch(self, arch):
        super().postbuild_arch(arch)
        java = join(self.get_build_dir(arch.arch), "bleak", "backends", "p4android", "java", ".")
        shprint(sh.cp, "-a", java, self.ctx.javaclass_dir)


recipe = BleakRecipe()
