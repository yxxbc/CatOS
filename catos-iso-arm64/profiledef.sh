#!/usr/bin/env bash
# shellcheck disable=SC2034,SC2154

iso_name="catos-arm64"
build_epoch="${SOURCE_DATE_EPOCH:-$(date +%s)}"
build_date="$(date --date="@${build_epoch}" +%Y%m%d)"
iso_label="CATOS_ARM64_${build_date}"
iso_publisher="CatOS"
iso_application="CatOS Live/Rescue CD"
iso_version="$(date --date="@${build_epoch}" +%Y.%m.%d)"
install_dir="arch"
buildmodes=('iso')
bootmodes=('uefi.grub')
arch="aarch64"
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
# ARM64 kernels are larger than x86_64, so keep the squashfs plain zstd.
airootfs_image_tool_options=('-comp' 'gzip' '-b' '256K')
file_permissions=(
  ["/etc/shadow"]="0:0:400"
  ["/root"]="0:0:750"
  ["/root/.automated_script.sh"]="0:0:755"
  ["/etc/pacman.d/scripts/customize_airootfs.sh"]="0:0:755"
  ["/usr/local/bin/choose-mirror"]="0:0:755"
  ["/usr/local/bin/Installation_guide"]="0:0:755"
  ["/usr/local/bin/livecd-sound"]="0:0:755"
  ["/usr/local/bin/remove-nvidia"]="0:0:755"
)
