# secrets.h: you type the Wi-Fi and the key

Do this **after** the server update (the key comes from step 4). Do not paste the key or password into any chat.

1. In your own terminal:

```bash
python3 /home/marven/Documents/FYP-ready-tomorrow/iot/make_secrets.py
```

   It asks for the Wi-Fi name, the Wi-Fi password and the device key (both hidden), then the device id
   . **Type `board2`**: that is the active device on the server (board1 is revoked). Server address and root certificate (ISRG Root X1) are filled in for you.
   It writes `firmware/final/camera_board_final/secrets.h`, readable by you only.

2. Wi-Fi must be 2.4 GHz with no sign-in page (a phone hotspot on 2.4 GHz is fine).

3. Upload the **camera** board only (the sensor board needs nothing). Make sure no other session is
   using the USB ports:

```bash
/home/marven/Documents/FYP-ready-tomorrow/firmware/upload.sh camera
```

4. Serial monitor at 115200, type `NET?`. Good: `wifi=OK last_http=200` within about a minute, `link_lines` rising.

| last_http | meaning |
|---|---|
| 200 | uploading |
| 400 | server not updated |
| 401 | wrong key or device id |
| negative, or 0 for long | Wi-Fi, address or certificate; or no line from the sensor board (check link_lines) |

`secrets.h` is private: never commit, zip or share the `firmware` folder with it inside.
