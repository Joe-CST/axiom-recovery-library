#!/bin/sh

# A microSD card or an adapter without SMART pass-through can leave no devices.
# systemd skips the optional monitor on 1 and reports a failure on 255.
/usr/sbin/smartd -q onecheck
case $? in
    0) exit 0 ;;
    17) exit 1 ;;
    *) exit 255 ;;
esac
