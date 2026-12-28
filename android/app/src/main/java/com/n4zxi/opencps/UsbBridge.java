package com.n4zxi.opencps;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.hardware.usb.UsbDevice;
import android.hardware.usb.UsbDeviceConnection;
import android.hardware.usb.UsbManager;
import android.os.Build;
import android.util.Log;

import com.hoho.android.usbserial.driver.UsbSerialDriver;
import com.hoho.android.usbserial.driver.UsbSerialPort;
import com.hoho.android.usbserial.driver.UsbSerialProber;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * USB host serial bridge for Android, used by the embedded Python serial_link.
 * Supports the CH340/CP2102/FTDI/PL2303 cables that the radio uses.
 */
public final class UsbBridge {
    private static final String TAG = "OpenCPS";
    private static final Object LOCK = new Object();
    private static Activity activity;
    private static UsbManager usbManager;
    private static UsbSerialPort port;
    private static UsbDeviceConnection connection;
    // Incoming bytes are fetched from USB in blocks of one radio page (2048 bytes) and
    // buffered. A larger block (4096 bytes) never completes for a 2048-byte page and
    // loses the data on timeout. A 2048-byte block completes as soon as the page ends,
    // and the USB stack drains the whole page without gaps between small transfers.
    private static final int USB_READ_CHUNK = 2048;
    private static final byte[] rxBuf = new byte[8192];
    private static int rxPos = 0;
    private static int rxLen = 0;

    private UsbBridge() {
    }

    public static void setActivity(Activity a) {
        activity = a;
        usbManager = (UsbManager) a.getApplicationContext().getSystemService(Context.USB_SERVICE);
    }

    private static String portId(UsbSerialDriver driver) {
        UsbDevice dev = driver.getDevice();
        return String.format(Locale.US, "%04x:%04x@%s", dev.getVendorId(), dev.getProductId(), dev.getDeviceName());
    }

    private static String driverName(UsbSerialDriver driver) {
        String n = driver.getClass().getSimpleName();
        if (n.endsWith("SerialDriver")) {
            n = n.substring(0, n.length() - "SerialDriver".length());
        }
        return n + " USB serial";
    }

    private static List<UsbSerialDriver> drivers() {
        if (usbManager == null) {
            return java.util.Collections.emptyList();
        }
        return UsbSerialProber.getDefaultProber().findAllDrivers(usbManager);
    }

    /** JSON list of available ports, for serial_link.list_ports(). */
    public static String listPortsJson() {
        JSONArray arr = new JSONArray();
        try {
            for (UsbSerialDriver d : drivers()) {
                String id = portId(d);
                String desc = driverName(d);
                JSONObject o = new JSONObject();
                o.put("device", id);
                o.put("label", desc + " (" + id + ")");
                o.put("description", desc);
                arr.put(o);
            }
        } catch (Exception ignored) {
        }
        return arr.toString();
    }

    private static void requestPermission(final Activity a, final UsbDevice dev) throws Exception {
        final CountDownLatch latch = new CountDownLatch(1);
        final boolean[] granted = { false };
        final BroadcastReceiver[] holder = new BroadcastReceiver[1];
        final String[] failure = { null };
        final String action = a.getPackageName() + ".USB_PERMISSION";
        a.runOnUiThread(() -> {
            try {
                BroadcastReceiver receiver = new BroadcastReceiver() {
                    @Override
                    public void onReceive(Context ctx, Intent intent) {
                        if (action.equals(intent.getAction())) {
                            granted[0] = intent.getBooleanExtra(UsbManager.EXTRA_PERMISSION_GRANTED, false);
                            Log.i(TAG, "USB permission result: " + granted[0]);
                            try {
                                a.unregisterReceiver(this);
                            } catch (Exception ignored) {
                            }
                            latch.countDown();
                        }
                    }
                };
                holder[0] = receiver;
                IntentFilter filter = new IntentFilter(action);
                if (Build.VERSION.SDK_INT >= 33) {
                    a.registerReceiver(receiver, filter, Context.RECEIVER_EXPORTED);
                } else {
                    a.registerReceiver(receiver, filter);
                }
                // The intent must be explicit (package set) to allow FLAG_MUTABLE on Android 14+.
                Intent permIntent = new Intent(action).setPackage(a.getPackageName());
                PendingIntent pi = PendingIntent.getBroadcast(a, 0, permIntent,
                        PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_MUTABLE);
                usbManager.requestPermission(dev, pi);
                Log.i(TAG, "USB permission dialog requested for " + dev.getDeviceName());
            } catch (Exception e) {
                Log.e(TAG, "USB permission request failed", e);
                failure[0] = e.getMessage();
                granted[0] = false;
                latch.countDown();
            }
        });
        boolean done = latch.await(90, TimeUnit.SECONDS);
        if (!done) {
            a.runOnUiThread(() -> {
                if (holder[0] != null) {
                    try {
                        a.unregisterReceiver(holder[0]);
                    } catch (Exception ignored) {
                    }
                }
            });
            throw new Exception("Timed out waiting for USB permission.");
        }
        if (!granted[0]) {
            if (failure[0] != null) {
                throw new Exception("USB permission request failed: " + failure[0]);
            }
            throw new Exception("USB permission was denied. Connect the cable and allow access.");
        }
    }

    /** Open a port by id. timeoutMs is kept for API symmetry with pyserial. */
    public static void open(String id, int baud, int timeoutMs) throws Exception {
        Activity a = activity;
        if (a == null || usbManager == null) {
            throw new Exception("The Android USB service is not ready.");
        }
        UsbSerialDriver target = null;
        UsbSerialPort p = null;
        for (UsbSerialDriver d : drivers()) {
            if (portId(d).equals(id)) {
                target = d;
                if (!d.getPorts().isEmpty()) {
                    p = d.getPorts().get(0);
                }
                break;
            }
        }
        if (target == null || p == null) {
            throw new Exception("The USB programming cable is not connected. Plug it into the tablet and try again.");
        }
        UsbDevice dev = target.getDevice();
        if (!usbManager.hasPermission(dev)) {
            requestPermission(a, dev);
        }
        if (!usbManager.hasPermission(dev)) {
            throw new Exception("USB permission was denied.");
        }
        UsbDeviceConnection conn = usbManager.openDevice(dev);
        if (conn == null) {
            throw new Exception("Cannot open the USB programming cable.");
        }
        try {
            p.open(conn);
            p.setParameters(baud, 8, UsbSerialPort.STOPBITS_1, UsbSerialPort.PARITY_NONE);
            p.setDTR(true);
            p.setRTS(true);
            Log.i(TAG, "USB port opened: " + id + " at " + baud + " baud");
        } catch (Exception e) {
            try {
                p.close();
            } catch (Exception ignored) {
            }
            conn.close();
            throw new Exception("Cannot set up the USB cable: " + e.getMessage());
        }
        synchronized (LOCK) {
            closeQuietly();
            port = p;
            connection = conn;
        }
    }

    public static byte[] read(int count, int timeoutMs) throws Exception {
        synchronized (LOCK) {
            if (port == null) {
                throw new Exception("The USB cable is not open.");
            }
            int want = Math.max(1, Math.min(count, 4096));
            long startedNs = System.nanoTime();
            long deadline = startedNs + Math.max(1, timeoutMs) * 1_000_000L;
            while (rxLen - rxPos < want) {
                long leftMs = (deadline - System.nanoTime()) / 1_000_000L;
                if (leftMs <= 0) {
                    break;
                }
                // Move unused bytes to the front when the buffer is full.
                if (rxLen + USB_READ_CHUNK > rxBuf.length) {
                    int avail = rxLen - rxPos;
                    if (rxPos > 0) {
                        System.arraycopy(rxBuf, rxPos, rxBuf, 0, avail);
                        rxPos = 0;
                        rxLen = avail;
                    }
                    if (rxLen + USB_READ_CHUNK > rxBuf.length) {
                        break;
                    }
                }
                byte[] tmp = new byte[USB_READ_CHUNK];
                int n;
                long started = System.nanoTime();
                try {
                    // Keep the IN transfer pending for the whole wait: a 1 s window ends right
                    // when the radio's answer arrives (about 1 s after a request).
                    n = port.read(tmp, (int) Math.min(leftMs, 60000L));
                } catch (Exception e) {
                    Log.e(TAG, "USB read failed", e);
                    throw new Exception("USB read error: " + e.getMessage());
                }
                if (n > 0) {
                    int takeNow = Math.min(n, USB_READ_CHUNK);
                    System.arraycopy(tmp, 0, rxBuf, rxLen, takeNow);
                    rxLen += takeNow;
                    if (takeNow != USB_READ_CHUNK) {
                        StringBuilder pv = new StringBuilder();
                        for (int i = 0; i < takeNow; i++) {
                            int c = tmp[i] & 0xFF;
                            pv.append(c >= 32 && c < 127 ? (char) c : '.');
                        }
                        Log.i(TAG, "USB short chunk " + takeNow + " (want " + want + ") at "
                                + ((System.nanoTime() - startedNs) / 1_000_000L) + " ms: " + pv);
                    }
                } else if ((System.nanoTime() - started) < 20_000_000L) {
                    Thread.sleep(2);
                }
            }
            int take = Math.max(0, Math.min(want, rxLen - rxPos));
            byte[] out = Arrays.copyOfRange(rxBuf, rxPos, rxPos + take);
            rxPos += take;
            if (take != want && take > 0) {
                Log.i(TAG, "USB partial " + take + "/" + want + " at "
                        + ((System.nanoTime() - startedNs) / 1_000_000L) + " ms");
            }
            if (take >= 16) {
                StringBuilder preview = new StringBuilder();
                for (int i = 0; i < Math.min(take, 60); i++) {
                    int c = out[i] & 0xFF;
                    preview.append(c >= 32 && c < 127 ? (char) c : '.');
                }
                Log.i(TAG, "USB read " + take + " bytes: " + preview);
            }
            return out;
        }
    }

    public static void write(byte[] data, int timeoutMs) throws Exception {
        synchronized (LOCK) {
            if (port == null) {
                throw new Exception("The USB cable is not open.");
            }
            try {
                port.write(data, data.length, Math.max(1, timeoutMs));
                Log.i(TAG, "USB wrote " + data.length + " bytes");
            } catch (Exception e) {
                Log.e(TAG, "USB write failed", e);
                throw new Exception("USB write error: " + e.getMessage());
            }
        }
    }

    public static void resetInput() {
        synchronized (LOCK) {
            rxPos = 0;
            rxLen = 0;
            if (port == null) {
                return;
            }
            byte[] buf = new byte[USB_READ_CHUNK];
            try {
                for (int i = 0; i < 16; i++) {
                    int n = port.read(buf, 30);
                    if (n <= 0) {
                        break;
                    }
                }
            } catch (Exception ignored) {
            }
        }
    }

    public static void close() {
        synchronized (LOCK) {
            closeQuietly();
        }
    }

    public static void closeQuietly() {
        rxPos = 0;
        rxLen = 0;
        if (port != null) {
            try {
                port.close();
            } catch (Exception ignored) {
            }
            port = null;
        }
        if (connection != null) {
            try {
                connection.close();
            } catch (Exception ignored) {
            }
            connection = null;
        }
    }
}
