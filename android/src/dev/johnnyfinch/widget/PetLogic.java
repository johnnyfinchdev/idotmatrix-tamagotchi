package dev.johnnyfinch.widget;

/**
 * Las mismas reglas que tamagotchi/pet.py, para que el widget funcione sin
 * arrancar Python. tests/test_widget.py comprueba que ambas dan lo mismo.
 */
public final class PetLogic {
    public static final double STEP = 60, MAX_CATCH_UP = 7 * 24 * 3600;
    public static final double HATCH_AGE = 60, ADULT_AGE = 24 * 3600;
    static final double HUNGER_RATE = 10, HAPPINESS_RATE = 8, ENERGY_RATE = 7;
    static final double HYGIENE_RATE = 5, POOP_HYGIENE_RATE = 15, SLEEP_RECOVERY = 25;
    static final double SLEEP_SLOWDOWN = 0.3, POOP_EVERY = 3 * 3600;

    public String name = "Pixel";
    public double hunger = 80, happiness = 80, energy = 80, hygiene = 100, health = 100;
    public double age = 0, poopTimer = 0, lastUpdate = 0;
    public boolean poop = false, sleeping = false, sick = false, alive = true;

    /** Mensaje y animación de respuesta (null si no hay). */
    public static final class Result {
        public final String message, reaction;
        Result(String message, String reaction) { this.message = message; this.reaction = reaction; }
    }

    static double clamp(double v) { return Math.max(0, Math.min(100, v)); }

    public boolean isEgg() { return age < HATCH_AGE; }

    public String stage() { return isEgg() ? "huevo" : age < ADULT_AGE ? "bebé" : "adulto"; }

    public String mood() {
        if (!alive) return "muerto";
        if (isEgg()) return "huevo";
        if (sleeping) return "dormido";
        if (sick) return "enfermo";
        if (hunger < 30) return "hambre";
        if (hygiene < 30 || poop) return "sucio";
        if (energy < 25) return "cansado";
        if (happiness < 35) return "triste";
        return "feliz";
    }

    /** Animación que corresponde al estado (como sprites.state_for). */
    public String state() {
        String mood = mood();
        if (mood.equals("dormido")) return "dormir";
        if (mood.equals("enfermo")) return "triste";
        if (mood.equals("feliz"))
            return Math.min(hunger, Math.min(happiness, hygiene)) > 65 ? "feliz" : "normal";
        return mood;
    }

    public void update(double now) {
        double elapsed = Math.min(Math.max(0, now - lastUpdate), MAX_CATCH_UP);
        lastUpdate = now;
        while (elapsed > 0 && alive) {
            double step = Math.min(STEP, elapsed);
            step(step);
            elapsed -= step;
        }
    }

    private void step(double seconds) {
        age += seconds;
        if (age < HATCH_AGE) return;
        double hours = seconds / 3600;
        double slow = sleeping ? SLEEP_SLOWDOWN : 1.0;
        hunger = clamp(hunger - HUNGER_RATE * hours * slow);
        happiness = clamp(happiness - HAPPINESS_RATE * hours * slow);
        if (sleeping) {
            energy = clamp(energy + SLEEP_RECOVERY * hours);
            if (energy >= 100) sleeping = false;
        } else {
            energy = clamp(energy - ENERGY_RATE * hours);
            poopTimer += seconds;
            if (poopTimer >= POOP_EVERY) {
                poop = true;
                poopTimer = 0;
            }
        }
        double dirt = poop ? POOP_HYGIENE_RATE : HYGIENE_RATE;
        hygiene = clamp(hygiene - dirt * hours * slow);

        int neglected = (hunger <= 0 ? 1 : 0) + (happiness <= 0 ? 1 : 0) + (hygiene <= 0 ? 1 : 0);
        if (hygiene < 15 || hunger <= 0) sick = true;
        double damage = 6.0 * neglected + (sick ? 3.0 : 0.0);
        if (damage > 0) health = clamp(health - damage * hours);
        else health = clamp(health + 2.0 * hours);
        if (health <= 0) {
            alive = false;
            sleeping = false;
        }
    }

    public Result act(String action) {
        if (!alive) return new Result(name + " ya no está. Empieza una mascota nueva.", null);
        if (isEgg()) return new Result("El huevo aún no ha eclosionado.", null);
        if (action.equals("toggle_sleep")) {
            if (!sleeping && energy >= 95) return new Result(name + " no tiene sueño.", "no");
            sleeping = !sleeping;
            return new Result(name + (sleeping ? " se ha dormido." : " se ha despertado."), null);
        }
        if (sleeping) return new Result("Shhh... " + name + " está durmiendo.", "no");
        switch (action) {
            case "feed":
                if (hunger >= 95) return new Result(name + " no tiene hambre.", "no");
                hunger = clamp(hunger + 30);
                return new Result("¡Ñam! " + name + " ha comido.", "comer");
            case "play":
                if (energy < 15) return new Result(name + " está demasiado cansado para jugar.", "no");
                happiness = clamp(happiness + 25);
                energy = clamp(energy - 10);
                hunger = clamp(hunger - 5);
                return new Result("¡" + name + " se lo ha pasado en grande!", "jugar");
            case "clean":
                poop = false;
                poopTimer = 0;
                hygiene = 100;
                return new Result("Todo limpio.", "banar");
            case "medicine":
                if (!sick) return new Result(name + " no está enfermo.", "no");
                sick = false;
                health = clamp(health + 30);
                return new Result(name + " se encuentra mejor.", "feliz");
            default:
                return new Result("", null);
        }
    }
}
