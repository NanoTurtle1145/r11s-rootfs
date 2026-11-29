# Enable the virtual keyboard in Plasma (desktop session)

`plasma-keyboard` refuses to run standalone:

```
Cannot run plasma-keyboard standalone. You can enable it in Plasma's
System Settings app, on the "Virtual Keyboard" page.
```

KWin starts it as an input method. Either use

```
System Settings → Input Devices → Virtual Keyboard → Plasma Keyboard → Apply
```

or write the setting directly (takes effect after a re-login / reboot):

```sh
kwriteconfig6 --file kwinrc --group Wayland --key InputMethod org.kde.plasma.keyboard
```

After it is active the keyboard appears when a text field gets focus; it can
also be forced with

```sh
gdbus call --session --dest org.kde.KWin \
  --object-path /VirtualKeyboard \
  --method org.kde.kwin.VirtualKeyboard.forceActivate
```

The overlay ships a custom `en_US` layout with sticky Ctrl/Alt, Tab/Esc, arrow
keys, a language-switch key and an ASCII (half-width) symbols page.
