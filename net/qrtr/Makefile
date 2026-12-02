# SPDX-License-Identifier: GPL-2.0-only
obj-$(CONFIG_QRTR) += qrtr.o
qrtr-y	:= af_qrtr.o ns.o

obj-$(CONFIG_QRTR_SMD) += qrtr-smd.o
qrtr-smd-y	:= smd.o
obj-$(CONFIG_QRTR_TUN) += qrtr-tun.o
qrtr-tun-y	:= tun.o
obj-$(CONFIG_QRTR_MHI) += qrtr-mhi.o
qrtr-mhi-y	:= mhi.o

# --- CLO soc-repo overlay additions (restored by fix_kbuild.py) ---
# SPDX-License-Identifier: GPL-2.0

ccflags-y += -I$(src)

qrtr-gunyah-objs += gunyah.o

qrtr-genpool-objs += genpool.o





obj-$(CONFIG_QRTR_GUNYAH) += qrtr-gunyah.o
obj-$(CONFIG_QRTR_GENPOOL) += qrtr-genpool.o
