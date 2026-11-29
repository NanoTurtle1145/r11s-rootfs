# Building the rootfs from scratch

## Partitioning (already done on a converted device)

```
p21 boot     64 MB   Android boot image (kernel + initramfs menu) or UEFI
p22 bootbak  64 MB   FAT32 ESP (only needed for the UEFI path)
p23 recovery 64 MB   TWRP (keep it)
p69 userdata  ~97 GB ext4: Debian at /, Arch at /roots/arch
```

## 1. Debian

```sh
mkfs.ext4 /dev/block/by-name/userdata
mount /dev/block/by-name/userdata /mnt
debootstrap --arch=arm64 trixie /mnt http://deb.debian.org/debian
# copy r11s-kernel modules
make -C /path/to/r11s-kernel INSTALL_MOD_PATH=/mnt modules_install
# apply overlay + packages
cp -a r11s-rootfs/debian/{overlay.tar.gz,packages.txt,setup.sh} /mnt/tmp/
chroot /mnt sh /tmp/setup.sh
```

## 2. Arch Linux ARM

```sh
mkdir /mnt/roots/arch
# extract the official ALARM aarch64 rootfs tarball into /mnt/roots/arch
cp -a r11s-rootfs/arch/* /mnt/roots/arch/tmp/
chroot /mnt/roots/arch sh /tmp/setup.sh
# same kernel modules
make -C /path/to/r11s-kernel INSTALL_MOD_PATH=/mnt/roots/arch modules_install
```

## 3. Boot menu

See [r11s-dualboot](https://github.com/NanoTurtle1145/r11s-dualboot):
build `boot-r11s-keys.img`, flash it to p21, and make sure
`/roots-choice` exists on the userdata root.
