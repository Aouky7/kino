package com.github.tvbox.osc.mobile.ui.settings;

import android.app.Activity;
import android.app.Dialog;
import android.content.Context;
import android.content.ContextWrapper;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import androidx.activity.result.ActivityResultCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.ActivityResultRegistry;
import androidx.activity.result.ActivityResultRegistryOwner;
import androidx.activity.result.contract.ActivityResultContracts;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

/** Dark, app-styled editor for <files>/mpv/mpv.conf, read by the MPV plugin on session start. */
public final class MpvConfDialog {
    private static final int LIMIT = 64 * 1024;
    private static final int BG = Color.parseColor("#1E1F24");
    private static final int STROKE = Color.parseColor("#33FFFFFF");
    private static final int TEXT = Color.parseColor("#F2F2F2");
    private static final int MUTED = Color.parseColor("#9AA0A6");
    private static final int FIELD = Color.parseColor("#2A2C33");
    private static final int FIELD_STROKE = Color.parseColor("#3A3C44");
    private static final int EDIT_TEXT = Color.parseColor("#E8E8E8");
    private static final int HINT = Color.parseColor("#70757A");
    private static final int ACCENT = Color.parseColor("#7ED6A0");

    private MpvConfDialog() {}

    public static File confFile(Context context) {
        return new File(new File(context.getFilesDir(), "mpv"), "mpv.conf");
    }

    public static String read(Context context) {
        File file = confFile(context);
        if (!file.isFile()) return "";
        try (FileInputStream input = new FileInputStream(file)) {
            return readStream(input);
        } catch (IOException | SecurityException error) {
            return "";
        }
    }

    public static boolean write(Context context, String content) {
        File file = confFile(context);
        File dir = file.getParentFile();
        if (dir != null && !dir.isDirectory() && !dir.mkdirs()) return false;
        try (FileOutputStream out = new FileOutputStream(file)) {
            out.write(content.getBytes(StandardCharsets.UTF_8));
            return true;
        } catch (IOException | SecurityException error) {
            return false;
        }
    }

    public static boolean clear(Context context) {
        File file = confFile(context);
        return !file.exists() || file.delete();
    }

    private static String readStream(InputStream input) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buffer = new byte[8192];
        int total = 0, count;
        while (total < LIMIT && (count = input.read(buffer, 0, Math.min(buffer.length, LIMIT - total))) > 0) {
            out.write(buffer, 0, count);
            total += count;
        }
        return new String(out.toByteArray(), StandardCharsets.UTF_8);
    }

    public static void open(final Context context) {
        if (context == null) return;
        final float density = context.getResources().getDisplayMetrics().density;
        final Dialog dialog = new Dialog(context);
        dialog.requestWindowFeature(Window.FEATURE_NO_TITLE);

        LinearLayout root = new LinearLayout(context);
        root.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable background = new GradientDrawable();
        background.setColor(BG);
        background.setCornerRadius(20 * density);
        background.setStroke(Math.max(1, (int) density), STROKE);
        root.setBackground(background);
        root.setPadding((int) (20 * density), (int) (18 * density), (int) (20 * density), (int) (12 * density));

        TextView title = new TextView(context);
        title.setText("mpv.conf");
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
        title.setTextColor(TEXT);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        root.addView(title);

        TextView hint = new TextView(context);
        hint.setText("\u6bcf\u884c key=value\uff0c\u4fdd\u5b58\u540e\u4e0b\u6b21\u8d77\u64ad\u751f\u6548");
        hint.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        hint.setTextColor(MUTED);
        LinearLayout.LayoutParams hintParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hintParams.topMargin = (int) (4 * density);
        root.addView(hint, hintParams);

        final EditText edit = new EditText(context);
        edit.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE
                | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        edit.setHorizontallyScrolling(false);
        edit.setGravity(Gravity.TOP | Gravity.START);
        edit.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        edit.setTypeface(Typeface.MONOSPACE);
        edit.setTextColor(EDIT_TEXT);
        edit.setHintTextColor(HINT);
        edit.setHint("volume-max=130\nprofile=high-quality\ndeband=yes");
        edit.setMinLines(8);
        edit.setMaxLines(16);
        edit.setPadding((int) (12 * density), (int) (12 * density), (int) (12 * density), (int) (12 * density));
        GradientDrawable field = new GradientDrawable();
        field.setColor(FIELD);
        field.setCornerRadius(12 * density);
        field.setStroke(Math.max(1, (int) density), FIELD_STROKE);
        edit.setBackground(field);
        edit.setText(read(context));
        LinearLayout.LayoutParams editParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        editParams.topMargin = (int) (14 * density);
        root.addView(edit, editParams);

        LinearLayout actions = new LinearLayout(context);
        actions.setOrientation(LinearLayout.HORIZONTAL);
        actions.setGravity(Gravity.CENTER_VERTICAL);
        final TextView importButton = actionButton(context, "\u5bfc\u5165", ACCENT);
        final TextView clearButton = actionButton(context, "\u6e05\u7a7a", ACCENT);
        final TextView cancelButton = actionButton(context, "\u53d6\u6d88", ACCENT);
        final TextView saveButton = actionButton(context, "\u4fdd\u5b58", ACCENT);
        actions.addView(importButton);
        actions.addView(clearButton);
        actions.addView(new View(context), new LinearLayout.LayoutParams(0, 1, 1f));
        actions.addView(cancelButton);
        actions.addView(saveButton);
        LinearLayout.LayoutParams actionParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        actionParams.topMargin = (int) (10 * density);
        root.addView(actions, actionParams);

        importButton.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { pick(context, edit); }
        });
        clearButton.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { edit.setText(""); }
        });
        cancelButton.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { dialog.dismiss(); }
        });
        saveButton.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                write(context, edit.getText().toString());
                dialog.dismiss();
            }
        });

        dialog.setContentView(root);
        Window window = dialog.getWindow();
        if (window != null) {
            window.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
            int width = (int) (context.getResources().getDisplayMetrics().widthPixels * 0.92f);
            window.setLayout(width, ViewGroup.LayoutParams.WRAP_CONTENT);
        }
        dialog.show();
    }

    private static TextView actionButton(Context context, String label, int color) {
        float density = context.getResources().getDisplayMetrics().density;
        TextView view = new TextView(context);
        view.setText(label);
        view.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        view.setTextColor(color);
        view.setPadding((int) (14 * density), (int) (10 * density), (int) (14 * density), (int) (10 * density));
        view.setClickable(true);
        view.setFocusable(true);
        return view;
    }

    private static void pick(final Context context, final EditText edit) {
        Activity activity = unwrap(context);
        if (!(activity instanceof ActivityResultRegistryOwner)) {
            Toast.makeText(context, "\u5f53\u524d\u754c\u9762\u4e0d\u652f\u6301\u9009\u62e9\u6587\u4ef6", Toast.LENGTH_SHORT).show();
            return;
        }
        final ActivityResultRegistry registry = ((ActivityResultRegistryOwner) activity).getActivityResultRegistry();
        final String key = "kore-mpvconf-import-" + System.nanoTime();
        ActivityResultCallback<Uri> callback = new ActivityResultCallback<Uri>() {
            @Override public void onActivityResult(Uri result) {
                registry.unregister(key);
                if (result == null) return;
                String text = readUri(context, result);
                if (text == null) {
                    Toast.makeText(context, "\u65e0\u6cd5\u8bfb\u53d6\u6240\u9009\u6587\u4ef6", Toast.LENGTH_SHORT).show();
                    return;
                }
                edit.setText(text);
                Toast.makeText(context, "\u5df2\u8f7d\u5165\uff0c\u6309\u4fdd\u5b58\u751f\u6548", Toast.LENGTH_SHORT).show();
            }
        };
        ActivityResultLauncher<String[]> launcher =
                registry.register(key, new ActivityResultContracts.OpenDocument(), callback);
        launcher.launch(new String[]{"*/*"});
    }

    private static Activity unwrap(Context context) {
        Context current = context;
        while (current instanceof ContextWrapper && !(current instanceof Activity)) {
            current = ((ContextWrapper) current).getBaseContext();
        }
        return current instanceof Activity ? (Activity) current : null;
    }

    private static String readUri(Context context, Uri uri) {
        try (InputStream input = context.getContentResolver().openInputStream(uri)) {
            return input == null ? null : readStream(input);
        } catch (IOException | RuntimeException error) {
            return null;
        }
    }
}
