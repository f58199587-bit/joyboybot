from os.path import dirname


def list_all_modules(package_dir):
    import glob
    from os.path import basename, isfile

    mod_paths = glob.glob(package_dir + "/*.py")
    all_modules = [
        basename(f)[:-3] for f in mod_paths if isfile(f) and f.endswith(".py") and not f.endswith("__init__.py")
    ]
    return all_modules


_PLUGINS = sorted(list_all_modules(dirname(__file__)))
__all__ = _PLUGINS + ["_PLUGINS"]
