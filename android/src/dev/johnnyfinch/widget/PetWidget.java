package dev.johnnyfinch.widget;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONException;
import org.json.JSONObject;
import org.kivy.android.PythonActivity;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

import dev.johnnyfinch.idotmatrixtamagotchi.R;

/** Widget de la pantalla de inicio. Comparte la partida (pet.json) con la app. */
public class PetWidget extends AppWidgetProvider {
    private static final String ACTION = "dev.johnnyfinch.widget.ACTION";
    private static final String EXTRA = "accion";
    private static final long REACTION_MS = 6000;
    private static int generation = 0;

    private static final int[] FRAMES = {R.id.frame0, R.id.frame1, R.id.frame2, R.id.frame3};

    /** La llama la app (desde Python) cuando cambia la mascota. */
    public static void refresh(Context context) {
        render(context, load(context), null, null);
    }

    @Override
    public void onUpdate(Context context, AppWidgetManager manager, int[] ids) {
        refresh(context);
    }

    @Override
    public void onAppWidgetOptionsChanged(Context context, AppWidgetManager manager, int id, Bundle options) {
        refresh(context);
    }

    @Override
    public void onReceive(final Context context, Intent intent) {
        if (!ACTION.equals(intent.getAction())) {
            super.onReceive(context, intent);
            return;
        }
        PetLogic pet = load(context);
        String action = intent.getStringExtra(EXTRA);
        PetLogic.Result result;
        if ("new".equals(action)) {
            double now = pet.lastUpdate;
            pet = new PetLogic();
            pet.lastUpdate = now;
            result = new PetLogic.Result("¡Un huevo nuevo! Eclosiona en un minuto.", null);
        } else {
            result = pet.act(action);
        }
        save(context, pet);
        render(context, pet, result.message, result.reaction);

        // A los pocos segundos vuelve a la animación normal y quita el mensaje
        final int mine = ++generation;
        final PendingResult pending = goAsync();
        new Handler(Looper.getMainLooper()).postDelayed(new Runnable() {
            @Override
            public void run() {
                if (mine == generation) refresh(context);
                pending.finish();
            }
        }, REACTION_MS);
    }

    // ---------- guardado, compatible con Pet.save / Pet.load ----------

    private static File saveFile(Context context) {
        return new File(context.getFilesDir(), "pet.json");
    }

    private static PetLogic load(Context context) {
        PetLogic pet = new PetLogic();
        double now = System.currentTimeMillis() / 1000.0;
        pet.lastUpdate = now;
        try (FileInputStream in = new FileInputStream(saveFile(context))) {
            byte[] bytes = new byte[(int) saveFile(context).length()];
            int read = 0;
            while (read < bytes.length) {
                int n = in.read(bytes, read, bytes.length - read);
                if (n < 0) break;
                read += n;
            }
            JSONObject json = new JSONObject(new String(bytes, 0, read, StandardCharsets.UTF_8));
            pet.name = json.optString("name", pet.name);
            pet.hunger = json.optDouble("hunger", pet.hunger);
            pet.happiness = json.optDouble("happiness", pet.happiness);
            pet.energy = json.optDouble("energy", pet.energy);
            pet.hygiene = json.optDouble("hygiene", pet.hygiene);
            pet.health = json.optDouble("health", pet.health);
            pet.age = json.optDouble("age", pet.age);
            pet.poopTimer = json.optDouble("poop_timer", pet.poopTimer);
            pet.lastUpdate = json.optDouble("last_update", now);
            pet.poop = json.optBoolean("poop", pet.poop);
            pet.sleeping = json.optBoolean("sleeping", pet.sleeping);
            pet.sick = json.optBoolean("sick", pet.sick);
            pet.alive = json.optBoolean("alive", pet.alive);
        } catch (IOException | JSONException e) {
            Log.i("PetWidget", "Sin partida guardada: " + e.getMessage());
        }
        pet.update(now);
        return pet;
    }

    private static void save(Context context, PetLogic pet) {
        File tmp = new File(context.getFilesDir(), "pet.json.widget");
        try {
            JSONObject json = new JSONObject();
            json.put("name", pet.name).put("hunger", pet.hunger).put("happiness", pet.happiness)
                .put("energy", pet.energy).put("hygiene", pet.hygiene).put("health", pet.health)
                .put("age", pet.age).put("poop_timer", pet.poopTimer).put("last_update", pet.lastUpdate)
                .put("poop", pet.poop).put("sleeping", pet.sleeping).put("sick", pet.sick)
                .put("alive", pet.alive);
            try (FileOutputStream out = new FileOutputStream(tmp)) {
                out.write(json.toString().getBytes(StandardCharsets.UTF_8));
            }
            if (!tmp.renameTo(saveFile(context))) Log.w("PetWidget", "No se pudo guardar");
        } catch (IOException | JSONException e) {
            Log.w("PetWidget", "No se pudo guardar", e);
        }
    }

    // ---------- dibujo ----------

    private static int drawable(Context context, String name) {
        return context.getResources().getIdentifier(name, "drawable", context.getPackageName());
    }

    private static String moodText(String mood) {
        switch (mood) {
            case "muerto": return "Ha fallecido";
            case "huevo": return "A punto de nacer";
            case "dormido": return "Durmiendo";
            case "enfermo": return "Está enfermo";
            case "hambre": return "Tiene hambre";
            case "sucio": return "Necesita limpieza";
            case "cansado": return "Tiene sueño";
            case "triste": return "Está triste";
            default: return "Está feliz";
        }
    }

    private static int speed(String state) {
        switch (state) {
            case "dormir": case "cansado": return 600;
            case "normal": return 500;
            case "comer": return 300;
            case "jugar": return 180;
            case "banar": return 220;
            case "egg": case "grave": return 400;
            default: return 350;
        }
    }

    private static PendingIntent game(Context context, String action, int code) {
        Intent intent = new Intent(context, PetWidget.class).setAction(ACTION).putExtra(EXTRA, action);
        intent.addFlags(Intent.FLAG_RECEIVER_FOREGROUND);
        return PendingIntent.getBroadcast(context, code, intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static PendingIntent openApp(Context context, String action, int code) {
        Intent intent = new Intent(context, PythonActivity.class)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        if (action != null) intent.putExtra(EXTRA, action);
        return PendingIntent.getActivity(context, code, intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static void bar(RemoteViews views, int normal, int low, int number, double value) {
        int rounded = (int) Math.round(value);
        views.setProgressBar(normal, 100, rounded, false);
        views.setProgressBar(low, 100, rounded, false);
        views.setViewVisibility(normal, value < 30 ? View.GONE : View.VISIBLE);
        views.setViewVisibility(low, value < 30 ? View.VISIBLE : View.GONE);
        views.setTextViewText(number, String.valueOf(rounded));
    }

    private static void render(Context context, PetLogic pet, String message, String reaction) {
        AppWidgetManager manager = AppWidgetManager.getInstance(context);
        for (int id : manager.getAppWidgetIds(new ComponentName(context, PetWidget.class))) {
            manager.updateAppWidget(id, views(context, pet, message, reaction,
                    manager.getAppWidgetOptions(id)));
        }
    }

    private static RemoteViews views(Context context, PetLogic pet, String message, String reaction,
                                     Bundle options) {
        RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.pet_widget);
        String mood = pet.mood();
        boolean special = mood.equals("muerto") || mood.equals("huevo");
        String state = mood.equals("muerto") ? "grave" : mood.equals("huevo") ? "egg"
                : reaction != null ? reaction : pet.state();

        int hours = (int) (pet.age / 3600);
        String age = hours < 48 ? hours + " h" : (hours / 24) + " días";
        String stage = pet.stage();
        views.setTextViewText(R.id.name, pet.name);
        views.setTextViewText(R.id.mood, Character.toUpperCase(stage.charAt(0)) + stage.substring(1)
                + " · " + age + " · " + moodText(mood));
        views.setTextViewText(R.id.message, message == null ? "" : message);

        for (int f = 0; f < FRAMES.length; f++)
            views.setImageViewResource(FRAMES[f], drawable(context, "pet_" + state + "_" + f));
        views.setInt(R.id.flipper, "setFlipInterval", speed(state));
        boolean overlays = !special && reaction == null;
        views.setViewVisibility(R.id.sick, overlays && pet.sick ? View.VISIBLE : View.GONE);
        views.setViewVisibility(R.id.poop, overlays && pet.poop ? View.VISIBLE : View.GONE);

        bar(views, R.id.bar_hunger, R.id.low_hunger, R.id.num_hunger, pet.hunger);
        bar(views, R.id.bar_happiness, R.id.low_happiness, R.id.num_happiness, pet.happiness);
        bar(views, R.id.bar_energy, R.id.low_energy, R.id.num_energy, pet.energy);
        bar(views, R.id.bar_hygiene, R.id.low_hygiene, R.id.num_hygiene, pet.hygiene);
        bar(views, R.id.bar_health, R.id.low_health, R.id.num_health, pet.health);

        boolean unavailable = special;
        int[] buttons = {R.id.feed, R.id.play, R.id.clean, R.id.toggle_sleep, R.id.medicine};
        String[] actions = {"feed", "play", "clean", "toggle_sleep", "medicine"};
        for (int i = 0; i < buttons.length; i++) {
            views.setOnClickPendingIntent(buttons[i], game(context, actions[i], i + 1));
            views.setTextColor(buttons[i], unavailable ? 0x66FFFFFF : 0xFFFFFFFF);
        }
        views.setTextViewText(R.id.toggle_sleep, pet.sleeping ? "Despertar" : "Dormir");
        // Muerta: huevo nuevo directamente. Viva: la app pide confirmación.
        views.setOnClickPendingIntent(R.id.new_pet,
                pet.alive ? openApp(context, "new", 11) : game(context, "new", 10));
        views.setOnClickPendingIntent(R.id.connect, openApp(context, "connect", 12));
        views.setOnClickPendingIntent(R.id.screen, openApp(context, null, 13));

        // En widgets pequeños se ocultan las barras para que quepa lo demás
        int height = options == null ? 0 : options.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT);
        views.setViewVisibility(R.id.stats, height > 0 && height < 320 ? View.GONE : View.VISIBLE);
        return views;
    }
}
