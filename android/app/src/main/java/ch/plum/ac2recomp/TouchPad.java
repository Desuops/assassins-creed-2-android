package ch.plum.ac2recomp;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;

/**
 * Custom AC2 on-screen touch gamepad layout:
 *   - Top-left: PAUSE (START), MAP (BACK), CAM (RS / Parkour Mode), CONFIRM (A)
 *   - Mid-left: Crosshair target-lock button (LT) + floating/idle left analog stick
 *   - Top-right: MEDS (D-Left), BLADE (D-Up), SWORD (D-Right), FISTS (D-Down)
 *   - Upper-right: INV (RB), MOVIE (LS), CENTER (LB)
 *   - Lower-right: PROFILE (RT high-profile toggle), HEAD (Y), PUNCH (X), GENTLE (B), FEET (A)
 *   - Free right-screen drag turns the camera (right analog stick).
 */
public class TouchPad extends View {
    public interface Listener { void onPad(int buttons, int lt, int rt, int lx, int ly, int rx, int ry); }
    public interface TapListener { void onTap(float nx, float ny); }

    static final int DUP = 0x0001, DDOWN = 0x0002, DLEFT = 0x0004, DRIGHT = 0x0008,
            START = 0x0010, BACK = 0x0020, LS = 0x0040, RS = 0x0080,
            LB = 0x0100, RB = 0x0200, A = 0x1000, B = 0x2000, X = 0x4000, Y = 0x8000;
    static final int LT = -1, RT = -2;

    enum Shape { CIRCLE, RECT, PILL, CROSSHAIR }

    /** Button positioned in units of view height; x measured from right edge when right=true. */
    static final class Btn {
        final String label;
        final int bit;
        final Shape shape;
        final boolean right;
        final float fx, fy, fw, fh; // for CIRCLE/CROSSHAIR: fw=radius*2, fh=radius*2
        float cx, cy, hw, hh;
        int pointer = -1;

        Btn(String label, int bit, Shape shape, boolean right, float fx, float fy, float fw, float fh) {
            this.label = label;
            this.bit = bit;
            this.shape = shape;
            this.right = right;
            this.fx = fx;
            this.fy = fy;
            this.fw = fw;
            this.fh = fh;
        }
    }

    private final Btn[] btns = {
            // Left cluster
            new Btn("PAUSE",   START,  Shape.RECT,      false, 0.200f, 0.145f, 0.180f, 0.092f),
            new Btn("MAP",     BACK,   Shape.RECT,      false, 0.405f, 0.145f, 0.180f, 0.092f),
            new Btn("CAM",     RS,     Shape.CIRCLE,    false, 0.600f, 0.145f, 0.142f, 0.142f),
            new Btn("CONFIRM", A,      Shape.RECT,      false, 0.200f, 0.280f, 0.180f, 0.092f),
            new Btn("",        LT,     Shape.CROSSHAIR, false, 0.560f, 0.485f, 0.138f, 0.138f),

            // Right top weapon bar (D-pad)
            new Btn("MEDS",    DLEFT,  Shape.RECT,      true,  0.710f, 0.170f, 0.160f, 0.086f),
            new Btn("BLADE",   DUP,    Shape.RECT,      true,  0.530f, 0.170f, 0.160f, 0.086f),
            new Btn("SWORD",   DRIGHT, Shape.RECT,      true,  0.350f, 0.170f, 0.160f, 0.086f),
            new Btn("FISTS",   DDOWN,  Shape.RECT,      true,  0.170f, 0.170f, 0.160f, 0.086f),

            // Right utility row
            new Btn("INV",     RB,     Shape.CIRCLE,    true,  0.590f, 0.305f, 0.138f, 0.138f),
            new Btn("MOVIE",   LS,     Shape.PILL,      true,  0.385f, 0.292f, 0.182f, 0.090f),
            new Btn("CENTER",  LB,     Shape.PILL,      true,  0.170f, 0.292f, 0.182f, 0.090f),

            // Right action cluster (High Profile + Head/Punch/Gentle/Feet diamond)
            new Btn("PROFILE", RT,     Shape.CIRCLE,    true,  0.505f, 0.510f, 0.140f, 0.140f),
            new Btn("HEAD",    Y,      Shape.CIRCLE,    true,  0.245f, 0.505f, 0.154f, 0.154f),
            new Btn("PUNCH",   X,      Shape.CIRCLE,    true,  0.375f, 0.640f, 0.154f, 0.154f),
            new Btn("GENTLE",  B,      Shape.CIRCLE,    true,  0.115f, 0.640f, 0.154f, 0.154f),
            new Btn("FEET",    A,      Shape.CIRCLE,    true,  0.245f, 0.780f, 0.154f, 0.154f),
    };

    void refreshLabels() { invalidate(); }

    private final Listener listener;
    private TapListener tapListener;
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint ring = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint text = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint glyph = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF rectTmp = new RectF();

    private int stickPointer = -1, camPointer = -1;
    private float stickX0, stickY0, stickX, stickY, camX, camY;
    private float camStartX, camStartY;
    private long stickDownTime, camDownTime;
    private boolean stickMoved, camMoved;
    private float camDx, camDy;                 // smoothed drag speed -> right stick
    private boolean highProfile;
    private long camLast;
    private int lastButtons, lastLt, lastRt, lastLx, lastLy, lastRx, lastRy;

    public TouchPad(Context c, Listener l) {
        this(c, l, null);
    }

    public TouchPad(Context c, Listener l, TapListener tl) {
        super(c);
        listener = l;
        tapListener = tl;
        ring.setStyle(Paint.Style.STROKE);
        glyph.setStyle(Paint.Style.STROKE);
        glyph.setStrokeCap(Paint.Cap.ROUND);
        text.setTextAlign(Paint.Align.CENTER);
        text.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
        text.setShadowLayer(3.5f, 0f, 1.5f, 0xCC000000);
        setHapticFeedbackEnabled(true);
    }

    private float stickRadius() { return getHeight() * 0.160f; }
    private boolean inStickZone(float x, float y) { return x < getWidth() * 0.42f && y > getHeight() * 0.36f; }
    private boolean inCameraZone(float x, float y) { return x >= getWidth() * 0.40f; }

    @Override protected void onSizeChanged(int w, int h, int ow, int oh) {
        for (Btn b : btns) {
            b.hw = b.fw * 0.5f * h;
            b.hh = b.fh * 0.5f * h;
            b.cx = b.right ? w - b.fx * h : b.fx * h;
            b.cy = b.fy * h;
        }
        ring.setStrokeWidth(Math.max(2.5f, h * 0.0052f));
        glyph.setStrokeWidth(Math.max(2.5f, h * 0.0055f));
    }

    private Btn hit(float x, float y) {
        for (Btn b : btns) {
            float dx = x - b.cx, dy = y - b.cy;
            if (b.shape == Shape.CIRCLE || b.shape == Shape.CROSSHAIR) {
                float rr = b.hw * 1.15f;
                if (dx * dx + dy * dy <= rr * rr) return b;
            } else {
                if (Math.abs(dx) <= b.hw * 1.08f && Math.abs(dy) <= b.hh * 1.12f) return b;
            }
        }
        return null;
    }

    @Override public boolean onTouchEvent(MotionEvent e) {
        int act = e.getActionMasked(), idx = e.getActionIndex(), id = e.getPointerId(idx);
        switch (act) {
            case MotionEvent.ACTION_DOWN:
            case MotionEvent.ACTION_POINTER_DOWN: {
                float x = e.getX(idx), y = e.getY(idx);
                Btn b = hit(x, y);
                if (b != null && b.pointer < 0) {
                    b.pointer = id;
                    if (b.bit == RT) highProfile = !highProfile;
                    performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
                } else if (b == null && stickPointer < 0 && inStickZone(x, y)) {
                    stickPointer = id; stickX0 = stickX = x; stickY0 = stickY = y;
                    stickDownTime = e.getEventTime(); stickMoved = false;
                } else if (b == null && camPointer < 0 && inCameraZone(x, y)) {
                    camPointer = id; camStartX = camX = x; camStartY = camY = y;
                    camDownTime = e.getEventTime(); camMoved = false;
                    camDx = camDy = 0; camLast = e.getEventTime();
                } else if (act == MotionEvent.ACTION_DOWN) return false;
                break;
            }
            case MotionEvent.ACTION_MOVE: {
                float tapSlop = Math.max(12f, getHeight() * 0.022f);
                for (int i = 0; i < e.getPointerCount(); i++) {
                    int pid = e.getPointerId(i);
                    if (pid == stickPointer) {
                        stickX = e.getX(i); stickY = e.getY(i);
                        if (Math.hypot(stickX - stickX0, stickY - stickY0) > tapSlop) stickMoved = true;
                    } else if (pid == camPointer) {
                        float nx = e.getX(i), ny = e.getY(i);
                        if (Math.hypot(nx - camStartX, ny - camStartY) > tapSlop) camMoved = true;
                        float dt = Math.max(8f, e.getEventTime() - camLast);
                        float vx = (nx - camX) / dt, vy = (ny - camY) / dt;
                        camDx = camDx * 0.5f + vx * 0.5f; camDy = camDy * 0.5f + vy * 0.5f;
                        camX = nx; camY = ny; camLast = e.getEventTime();
                    }
                }
                break;
            }
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_POINTER_UP:
            case MotionEvent.ACTION_CANCEL:
                if (act == MotionEvent.ACTION_CANCEL) { reset(); break; }
                if (id == stickPointer) {
                    if (!stickMoved && e.getEventTime() - stickDownTime < 300 && tapListener != null && getWidth() > 0 && getHeight() > 0) {
                        tapListener.onTap(stickX / getWidth(), stickY / getHeight());
                    }
                    stickPointer = -1; stickMoved = false;
                }
                if (id == camPointer) {
                    if (!camMoved && e.getEventTime() - camDownTime < 300 && tapListener != null && getWidth() > 0 && getHeight() > 0) {
                        tapListener.onTap(camX / getWidth(), camY / getHeight());
                    }
                    camPointer = -1; camMoved = false; camDx = camDy = 0;
                }
                for (Btn b : btns) if (b.pointer == id) b.pointer = -1;
                break;
        }
        report();
        invalidate();
        return true;
    }

    void reset() {
        stickPointer = camPointer = -1; camDx = camDy = 0; highProfile = false;
        for (Btn b : btns) b.pointer = -1;
        report();
        invalidate();
    }

    private static int clamp(float v) { return Math.max(-32767, Math.min(32767, Math.round(v))); }

    private void report() {
        int buttons = 0, lt = 0, rt = highProfile ? 255 : 0, lx = 0, ly = 0, rx = 0, ry = 0;
        for (Btn b : btns) {
            if (b.pointer < 0) continue;
            if (b.bit == LT) lt = 255; else if (b.bit != RT) buttons |= b.bit;
        }
        if (stickPointer >= 0) {
            float r = stickRadius(), dx = (stickX - stickX0) / r, dy = (stickY - stickY0) / r;
            float len = (float) Math.hypot(dx, dy);
            if (len > 1f) { dx /= len; dy /= len; }
            lx = clamp(dx * 32767f); ly = clamp(-dy * 32767f);
        }
        if (camPointer >= 0) {
            rx = clamp(camDx / 1.2f * 32767f); ry = clamp(-camDy / 1.2f * 32767f);
        }
        if (buttons != lastButtons || lt != lastLt || rt != lastRt || lx != lastLx || ly != lastLy || rx != lastRx || ry != lastRy) {
            lastButtons = buttons; lastLt = lt; lastRt = rt; lastLx = lx; lastLy = ly; lastRx = rx; lastRy = ry;
            listener.onPad(buttons, lt, rt, lx, ly, rx, ry);
        }
        if (camPointer >= 0 && (camDx != 0 || camDy != 0)) {
            removeCallbacks(decay); postDelayed(decay, 40);
        }
    }

    private final Runnable decay = () -> {
        if (camPointer < 0) return;
        camDx *= 0.6f; camDy *= 0.6f;
        if (Math.abs(camDx) < 0.02f && Math.abs(camDy) < 0.02f) { camDx = camDy = 0; }
        report();
    };

    private void drawCrosshair(Canvas c, float cx, float cy, float r, int color) {
        glyph.setColor(color);
        float innerR = r * 0.44f;
        c.drawCircle(cx, cy, innerR, glyph);
        float t0 = innerR * 0.55f, t1 = r * 0.68f;
        c.drawLine(cx, cy - t1, cx, cy - t0, glyph);
        c.drawLine(cx, cy + t0, cx, cy + t1, glyph);
        c.drawLine(cx - t1, cy, cx - t0, cy, glyph);
        c.drawLine(cx + t0, cy, cx + t1, cy, glyph);
        fill.setColor(color);
        c.drawCircle(cx, cy, Math.max(3f, r * 0.11f), fill);
    }

    @Override protected void onDraw(Canvas c) {
        float h = getHeight();
        for (Btn b : btns) {
            boolean latched = (b.bit == RT && highProfile);
            boolean pressed = (b.pointer >= 0);
            boolean on = pressed || latched;

            int strokeCol = latched ? Color.argb(245, 255, 196, 0)
                    : pressed ? Color.argb(245, 255, 255, 255)
                    : Color.argb(205, 220, 226, 236);
            int fillCol = latched ? Color.argb(120, 255, 196, 0)
                    : pressed ? Color.argb(120, 255, 255, 255)
                    : Color.argb(105, 10, 12, 18);
            int labelCol = latched ? Color.argb(255, 255, 228, 110)
                    : pressed ? Color.argb(255, 255, 255, 255)
                    : Color.argb(235, 240, 244, 250);

            fill.setColor(fillCol);
            ring.setColor(strokeCol);

            if (b.shape == Shape.CIRCLE || b.shape == Shape.CROSSHAIR) {
                c.drawCircle(b.cx, b.cy, b.hw, fill);
                c.drawCircle(b.cx, b.cy, b.hw, ring);
            } else if (b.shape == Shape.RECT) {
                rectTmp.set(b.cx - b.hw, b.cy - b.hh, b.cx + b.hw, b.cy + b.hh);
                c.drawRect(rectTmp, fill);
                c.drawRect(rectTmp, ring);
            } else {
                rectTmp.set(b.cx - b.hw, b.cy - b.hh, b.cx + b.hw, b.cy + b.hh);
                c.drawRoundRect(rectTmp, b.hh, b.hh, fill);
                c.drawRoundRect(rectTmp, b.hh, b.hh, ring);
            }

            if (b.shape == Shape.CROSSHAIR) {
                drawCrosshair(c, b.cx, b.cy, b.hw, labelCol);
            } else if (!b.label.isEmpty()) {
                text.setColor(labelCol);
                float sz = h * 0.034f;
                text.setTextSize(sz);
                float maxW = (b.shape == Shape.CIRCLE ? b.hw * 1.62f : b.hw * 1.72f);
                float tw = text.measureText(b.label);
                if (tw > maxW && tw > 0f) text.setTextSize(sz * (maxW / tw));
                Paint.FontMetrics fm = text.getFontMetrics();
                float baseline = b.cy - (fm.ascent + fm.descent) * 0.5f;
                c.drawText(b.label, b.cx, baseline, text);
            }
        }

        // Left analog stick (double-ring with filled inner thumbstick knob)
        float r = stickRadius();
        float sx0 = stickPointer >= 0 ? stickX0 : Math.min(getWidth() * 0.16f, h * 0.29f);
        float sy0 = stickPointer >= 0 ? stickY0 : h * 0.715f;
        float dx = 0f, dy = 0f;
        if (stickPointer >= 0) {
            dx = stickX - stickX0;
            dy = stickY - stickY0;
            float len = (float) Math.hypot(dx, dy);
            if (len > r) { dx = dx / len * r; dy = dy / len * r; }
        }
        fill.setColor(Color.argb(95, 10, 12, 18));
        c.drawCircle(sx0, sy0, r, fill);
        ring.setColor(Color.argb(stickPointer >= 0 ? 235 : 200, 220, 226, 236));
        c.drawCircle(sx0, sy0, r, ring);

        float knobR = r * 0.56f;
        fill.setColor(Color.argb(stickPointer >= 0 ? 180 : 140, 88, 94, 106));
        c.drawCircle(sx0 + dx, sy0 + dy, knobR, fill);
        ring.setColor(Color.argb(stickPointer >= 0 ? 245 : 210, 226, 232, 242));
        c.drawCircle(sx0 + dx, sy0 + dy, knobR, ring);
    }
}
