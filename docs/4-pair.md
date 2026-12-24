# 4. Pair it

You need a Thread border router and Home Assistant with the Matter integration.
Pair within an hour of switching the sensor on. After that, take the jumper cap off for a few seconds and put it back.

![Pairing code](img/pairing-qr.png)

**Number:** `3497-011-2332`

1. Keep the sensor close to your phone, and turn Bluetooth on.
2. In the Home Assistant phone app: **Settings > Connectivity > Matter > Add device**, then **No. It's new**.
3. Scan the code above, or type the number.

The LED goes off when it has joined. That is normal and saves the battery.

## Android
Android pairs through Google, and Google only accepts home-made devices that are registered to your account. Do this once:
1. Open the [Google Home Developer Console](https://console.home.google.com/) with the same Google account as your phone.
2. Create a project and add a **Matter integration**.
3. Device type **Sensor**, vendor ID **0xFFF1** (test), product ID **0x800D**.
4. Click **Save & continue**, wait a few minutes, then pair.

If Home Assistant runs your Thread network, first sync it to the phone: app **Settings > Companion app > Troubleshooting > Sync Thread credentials**.

## iPhone
If it shows an **Uncertified Accessory** warning, select **Add Anyway**. Not tested by us.

## Security
Every board has the same public test code. That is fine at home, because the code only works while the sensor is in pairing mode. Don't sell boards with it.

Next: [print the case](5-case.md)
