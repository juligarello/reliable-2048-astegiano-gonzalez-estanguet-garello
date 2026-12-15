import ar.edu.unrc.game2048.Cell;

public class PruebaCell {
    public static void main(String[] args) {
        try {
            System.out.println(new Cell(3).getValue());
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }
    }
}