package com.flaze;

import android.content.Context;
import android.content.res.Configuration;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import android.os.Bundle;
import android.util.AttributeSet;
import android.util.SparseIntArray;
import android.view.HapticFeedbackConstants;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.animation.AnimationUtils;

import androidx.annotation.NonNull;
import androidx.core.view.ViewCompat;
import androidx.core.view.accessibility.AccessibilityNodeInfoCompat;
import androidx.customview.widget.ExploreByTouchHelper;

import java.util.List;

/** One touch surface: independent fingers, glissando, and accessible virtual keys. */
public final class PianoKeyboardView extends View {
    private static final int[] WHITE = {0, 2, 4, 5, 7, 9, 11, 12, 14, 16, 17, 19, 21, 23};
    private static final int[] BLACK = {1, 3, 6, 8, 10, 13, 15, 18, 20, 22};
    private static final int[] BLACK_AFTER = {0, 1, 3, 4, 5, 7, 8, 10, 11, 12};
    private static final String[] NAMES = {"C", "C sharp", "D", "D sharp", "E", "F", "F sharp", "G", "G sharp", "A", "A sharp", "B"};
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF rect = new RectF();
    private final SparseIntArray fingers = new SparseIntArray();
    private final int[] held = new int[24];
    private final boolean[] shown = new boolean[24];
    private final KeyAccessibility accessibility;
    private int base = 48;
    private int whiteCount = 7;
    private int touchGeneration;
    private boolean labels = true;
    private NoteListener listener;
    private LinearGradient whiteFinish, blackFinish, whiteGlow, blackGlow;
    private boolean dark;
    private boolean haptics = true;
    /** Per-key press depth, 0 (up) to 1 (down); eased each frame so presses and releases animate. */
    private final float[] depth = new float[24];
    private long lastFrame;

    public PianoKeyboardView(Context context, AttributeSet attrs) {
        super(context, attrs);
        setFocusable(true);
        accessibility = new KeyAccessibility(this);
        ViewCompat.setAccessibilityDelegate(this, accessibility);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_YES);
    }
    public void setNoteListener(NoteListener listener) { this.listener = listener; }
    public void setBase(int note) { releaseAll(); base = note; accessibility.invalidateRoot(); invalidate(); }
    public void setLabels(boolean value) { labels = value; invalidate(); }
    public void setHaptics(boolean value) { haptics = value; }
    /** Lights a key for a note played by the app itself (replay), without touching audio or listeners. */
    public void showNote(int note, boolean on) {
        int key = note - base;
        if (key < 0 || key >= shown.length) return;
        shown[key] = on; invalidate();
    }
    private void tap() {
        if (haptics) performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
    }
    private float width() { return getWidth() / (float) whiteCount; }
    @Override protected void onSizeChanged(int w, int h, int oldw, int oldh) {
        releaseAll();
        whiteCount = w / getResources().getDisplayMetrics().density >= 700 ? 14 : 7;
        dark = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        whiteFinish = new LinearGradient(0, 0, 0, h, dark ? 0xFFB7C8C5 : 0xFFFFFFFF,
                dark ? 0xFF859D98 : 0xFFDDE6E2, Shader.TileMode.CLAMP);
        blackFinish = new LinearGradient(0, 0, 0, h * .61f, 0xFF39474D, 0xFF0B1217, Shader.TileMode.CLAMP);
        whiteGlow = new LinearGradient(0, 0, 0, h, 0xFFA8F0E0, 0xFF43C9AE, Shader.TileMode.CLAMP);
        blackGlow = new LinearGradient(0, 0, 0, h * .61f, 0xFF2C9F8B, 0xFF0F5A4E, Shader.TileMode.CLAMP);
        accessibility.invalidateRoot();
    }

    private RectF bounds(int key) {
        float w = width();
        for (int i = 0; i < BLACK.length; i++) if (BLACK[i] == key)
            return new RectF((BLACK_AFTER[i] + 1) * w - w * .31f, 0,
                    (BLACK_AFTER[i] + 1) * w + w * .31f, getHeight() * .61f);
        for (int i = 0; i < WHITE.length; i++) if (WHITE[i] == key)
            return new RectF(i * w, 0, (i + 1) * w, getHeight());
        return new RectF();
    }
    private int hit(float x, float y) {
        if (x < 0 || x >= getWidth() || y < 0 || y >= getHeight()) return -1;
        for (int key : BLACK) if (key < (whiteCount == 7 ? 12 : 24) && bounds(key).contains(x, y)) return key;
        return WHITE[Math.min(whiteCount - 1, (int) (x / width()))];
    }
    @Override protected void onDraw(@NonNull Canvas canvas) {
        super.onDraw(canvas);
        canvas.drawColor(dark ? 0xFF09110F : 0xFF53635E);
        stepAnimation();
        for (int key : WHITE) if (key < (whiteCount == 7 ? 12 : 24)) drawKey(canvas, key, false);
        for (int key : BLACK) if (key < (whiteCount == 7 ? 12 : 24)) drawKey(canvas, key, true);
    }
    /** Eases every key toward its target depth: fast attack, softer release. */
    private void stepAnimation() {
        long now = AnimationUtils.currentAnimationTimeMillis();
        float dt = lastFrame == 0 ? 16 : Math.min(48, now - lastFrame);
        lastFrame = now;
        boolean moving = false;
        for (int i = 0; i < depth.length; i++) {
            float target = held[i] > 0 || shown[i] ? 1f : 0f, d = depth[i];
            if (d == target) continue;
            float rate = target > d ? .035f : .011f;
            d += (target - d) * (1f - (float) Math.exp(-dt * rate));
            if (Math.abs(target - d) < .01f) d = target; else moving = true;
            depth[i] = d;
        }
        if (moving) postInvalidateOnAnimation(); else lastFrame = 0;
    }
    private void drawKey(Canvas canvas, int key, boolean black) {
        rect.set(bounds(key));
        float density = getResources().getDisplayMetrics().density;
        rect.inset(density, density);
        float press = depth[key];
        paint.setAlpha(255);
        paint.setShader(black ? blackFinish : whiteFinish);
        paint.setColor(Color.WHITE);
        canvas.drawRoundRect(rect, 4 * density, 4 * density, paint);
        if (press > 0) {
            paint.setShader(black ? blackGlow : whiteGlow);
            paint.setAlpha(Math.round(press * 255));
            canvas.drawRoundRect(rect, 4 * density, 4 * density, paint);
            paint.setAlpha(255);
        }
        paint.setShader(null);
        paint.setColor(black ? 0xFF060D11 : dark ? 0xFF526D66 : 0xFFACBDB6);
        canvas.drawRoundRect(rect.left, rect.bottom - (5 - 3 * press) * density,
                rect.right, rect.bottom, 2 * density, 2 * density, paint);
        if (black) {
            paint.setColor(0xFF63747C);
            canvas.drawLine(rect.left + 3 * density, rect.top + 2 * density,
                    rect.right - 3 * density, rect.top + 2 * density, paint);
        }
        if (!black && labels) {
            paint.setColor(0xFF203B33);
            paint.setTextSize(Math.min(width() * .32f, 14 * getResources().getDisplayMetrics().scaledDensity));
            paint.setTextAlign(Paint.Align.CENTER);
            canvas.drawText(NAMES[key % 12] + ((base + key) / 12 - 1), rect.centerX(), rect.bottom - 12 * density, paint);
        }
    }
    private void press(int key) {
        if (key < 0) return;
        if (held[key]++ == 0 && listener != null) listener.onNoteOn(base + key);
        invalidate();
    }
    private void release(int key) {
        if (key < 0 || held[key] == 0) return;
        if (--held[key] == 0 && listener != null) listener.onNoteOff(base + key);
        invalidate();
    }
    public void releaseAll() {
        touchGeneration++;
        fingers.clear();
        java.util.Arrays.fill(shown, false);
        for (int i = 0; i < held.length; i++) {
            if (held[i] > 0) { held[i] = 1; release(i); }
        }
    }
    @Override public boolean onTouchEvent(MotionEvent event) {
        if (!isEnabled()) return true;
        int action = event.getActionMasked(), index = event.getActionIndex();
        if (action == MotionEvent.ACTION_DOWN || action == MotionEvent.ACTION_POINTER_DOWN) {
            getParent().requestDisallowInterceptTouchEvent(true);
            int key = hit(event.getX(index), event.getY(index));
            fingers.put(event.getPointerId(index), key);
            press(key);
            if (key >= 0) tap();
        } else if (action == MotionEvent.ACTION_MOVE) {
            for (int i = 0; i < event.getPointerCount(); i++) {
                int id = event.getPointerId(i), before = fingers.get(id, -1);
                int next = hit(event.getX(i), event.getY(i));
                if (before != next) { release(before); press(next); fingers.put(id, next); if (next >= 0) tap(); }
            }
        } else if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_POINTER_UP) {
            int id = event.getPointerId(index);
            release(fingers.get(id, -1)); fingers.delete(id);
            if (action == MotionEvent.ACTION_UP) { performClick(); getParent().requestDisallowInterceptTouchEvent(false); }
        } else if (action == MotionEvent.ACTION_CANCEL) releaseAll();
        return true;
    }
    @Override public boolean performClick() { super.performClick(); return true; }
    @Override public boolean dispatchHoverEvent(MotionEvent event) {
        return accessibility.dispatchHoverEvent(event) || super.dispatchHoverEvent(event);
    }
    @Override public boolean dispatchKeyEvent(KeyEvent event) {
        return accessibility.dispatchKeyEvent(event) || super.dispatchKeyEvent(event);
    }
    @Override protected void onFocusChanged(boolean focused, int direction, Rect previous) {
        super.onFocusChanged(focused,direction,previous);
        accessibility.onFocusChanged(focused,direction,previous);
    }
    private final class KeyAccessibility extends ExploreByTouchHelper {
        KeyAccessibility(View host) { super(host); }
        @Override protected int getVirtualViewAt(float x, float y) { int key = hit(x, y); return key < 0 ? INVALID_ID : key; }
        @Override protected void getVisibleVirtualViews(List<Integer> ids) { for (int i = 0; i < (whiteCount == 7 ? 12 : 24); i++) ids.add(i); }
        @Override protected void onPopulateNodeForVirtualView(int id, @NonNull AccessibilityNodeInfoCompat node) {
            node.setContentDescription(NAMES[id % 12] + " " + ((base + id) / 12 - 1));
            Rect r = new Rect(); bounds(id).roundOut(r); node.setBoundsInParent(r);
            node.setClassName("android.widget.Button"); node.setClickable(true);
            node.addAction(AccessibilityNodeInfoCompat.ACTION_CLICK);
        }
        @Override protected boolean onPerformActionForVirtualView(int id, int action, Bundle args) {
            if (action != AccessibilityNodeInfoCompat.ACTION_CLICK || !isEnabled()) return false;
            int generation = touchGeneration;
            press(id); postDelayed(() -> { if (generation == touchGeneration) release(id); }, 250); return true;
        }
    }
    public interface NoteListener { void onNoteOn(int note); void onNoteOff(int note); }
}
