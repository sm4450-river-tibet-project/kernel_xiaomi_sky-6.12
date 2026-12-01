#!/usr/bin/env python3
"""Re-apply the two build-glue fixes that a tree restore wipes out.

apply_merge.sh starts with `git checkout -- .`, so anything we patch into the
tracked tree by hand is gone on the next run.  This script puts both fixes back.
It is idempotent: run it as often as you like.

1. scripts/Makefile.modpost -- drop the stale CLO tail that fix_kbuild.py
   appends.  CLO's copy is byte-identical to the GKI 6.12 one, which predates
   ACK's $(objtree) prefixes, so the appended tail re-adds
   `include include/config/auto.conf` and `-i Module.symvers` *outside* the
   KBUILD_EXTMOD guard on top of ACK's `-i $(objtree)/Module.symvers`.  With
   objtree == "." those are the same file, modpost reads it twice, and every
   symbol reports "exported twice".

2. Makefile -- anchor a relative M= to the source tree in __sub-make.  kbuild
   documents M= as relative to $(srctree), but __sub-make chdir's into
   $(abs_objtree) before recursing, so `M=../sky-modules/xiaomi` stops
   resolving and the module build dies with
       make[4]: *** No rule to make target '../sky-modules/xiaomi/Makefile'.
   Passing KBUILD_EXTMOD explicitly keeps M= itself relative, which matters for
   techpack Makefiles that build paths as $(KERNEL_SRC)/$(M).

  python3 fix_submake.py            # dry run
  python3 fix_submake.py --apply    # write
"""
import io
import os
import sys

APPLY = "--apply" in sys.argv
ROOT = os.environ.get("KERNEL_TREE") or os.path.expanduser(
    "~/los/kernel/xiaomi/sky")

MARKER = "# --- CLO soc-repo overlay additions (restored by fix_kbuild.py) ---"

# The upstream __sub-make rule, as ACK ships it.
SUBMAKE_OLD = (
    "__sub-make:\n"
    "\t$(Q)$(MAKE) $(no-print-directory) -C $(abs_objtree) \\\n"
    "\t-f $(abs_srctree)/Makefile $(MAKECMDGOALS)\n"
)
# Same rule with the relative-M= anchor appended.
SUBMAKE_NEW = (
    "__sub-make:\n"
    "\t$(Q)$(MAKE) $(no-print-directory) -C $(abs_objtree) \\\n"
    "\t-f $(abs_srctree)/Makefile $(MAKECMDGOALS) \\\n"
    "\t$(if $(KBUILD_EXTMOD),KBUILD_EXTMOD=$(abspath $(KBUILD_EXTMOD)))\n"
)
ANCHOR = "KBUILD_EXTMOD=$(abspath $(KBUILD_EXTMOD))"


def read(rel):
    with io.open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def write(rel, text):
    if APPLY:
        with io.open(os.path.join(ROOT, rel), "w", encoding="utf-8",
                     newline="\n") as f:
            f.write(text)


def fix_modpost():
    rel = "scripts/Makefile.modpost"
    t = read(rel)
    i = t.find(MARKER)
    if i == -1:
        print("modpost: no CLO tail, left alone")
        return
    head, tail = t[:i], t[i:]
    # Only strip when the tail is the stale pre-objtree duplicate.
    if "-i Module.symvers" not in tail or "objtree)/Module.symvers" not in head:
        print("modpost: marker present but tail looks live, left alone")
        return
    write(rel, head.rstrip("\n") + "\n")
    print("modpost: dropped the stale CLO tail (%d bytes)%s"
          % (len(tail), "" if APPLY else " [dry run]"))


def fix_submake():
    rel = "Makefile"
    t = read(rel)
    if ANCHOR in t:
        print("Makefile: relative M= already anchored")
        return
    n = t.count(SUBMAKE_OLD)
    if n != 1:
        print("Makefile: __sub-make pattern matched %d times, left alone" % n)
        return
    write(rel, t.replace(SUBMAKE_OLD, SUBMAKE_NEW))
    print("Makefile: anchored relative M= in __sub-make%s"
          % ("" if APPLY else " [dry run]"))


# Mainline's of_platform.h includes only mod_devicetable.h -- it declares the
# of_platform_*() functions and forward-declares struct of_device_id, but the
# of_device_is_compatible()/of_property_read_*()/of_match_node() prototypes live
# in of.h.  In-tree drivers that call those include <linux/of.h> themselves.
# CLO's out-of-tree module tree (sky-modules/qcom/opensource/*) does not: 25+
# files across camera, video, graphics, audio, display and mmrm include only
# of_platform.h, so they build on CLO's tree (whose of_platform.h does pull in
# of.h) and fail here with
#     error: call to undeclared function 'of_device_is_compatible'
#     ISO C99 and later do not support implicit function declarations
# Fixing it once in the header covers every module instead of patching each
# driver.  There is no include cycle: neither property.h nor mod_devicetable.h
# includes of.h.
OF_PLATFORM_REL = "include/linux/of_platform.h"
OF_PLATFORM_ANCHOR = "#include <linux/mod_devicetable.h>\n"
OF_PLATFORM_ADD = "#include <linux/of.h>\n"


def fix_of_platform():
    rel = OF_PLATFORM_REL
    try:
        t = read(rel)
    except OSError:
        print("of_platform.h: missing, left alone")
        return
    if OF_PLATFORM_ADD in t:
        print("of_platform.h: already includes linux/of.h")
        return
    n = t.count(OF_PLATFORM_ANCHOR)
    if n != 1:
        print("of_platform.h: anchor matched %d times, left alone" % n)
        return
    write(rel, t.replace(OF_PLATFORM_ANCHOR,
                         OF_PLATFORM_ANCHOR + OF_PLATFORM_ADD, 1))
    print("of_platform.h: now includes linux/of.h (fixes of_* in CLO modules)%s"
          % ("" if APPLY else " [dry run]"))


if __name__ == "__main__":
    fix_modpost()
    fix_submake()
    fix_of_platform()
