import dev.johnnyfinch.widget.PetLogic;
import java.util.Scanner;

/** Lee un estado y una lista de operaciones; escribe el resultado de cada una. */
public class Harness {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in, "UTF-8");
        while (in.hasNext()) {
            PetLogic p = new PetLogic();
            p.hunger = Double.parseDouble(in.next());
            p.happiness = Double.parseDouble(in.next());
            p.energy = Double.parseDouble(in.next());
            p.hygiene = Double.parseDouble(in.next());
            p.health = Double.parseDouble(in.next());
            p.age = Double.parseDouble(in.next());
            int ops = in.nextInt();
            for (int i = 0; i < ops; i++) {
                String op = in.next(), reaction = "-";
                if (op.equals("wait")) p.update(Double.parseDouble(in.next()));
                else {
                    String r = p.act(op).reaction;
                    if (r != null) reaction = r;
                }
                System.out.println(p.hunger + " " + p.happiness + " " + p.energy + " " + p.hygiene
                        + " " + p.health + " " + p.age + " " + p.poop + " " + p.sleeping + " "
                        + p.sick + " " + p.alive + " " + p.state() + " " + reaction);
            }
        }
    }
}
