import ar.edu.unrc.game2048.Cell;

public class PruebaCell {
    public static void main(String[] args) {
        try {
            Cell c = new Cell(1073741824); // 2^30, válido
            Cell d = c.mergeWith(c);       // unión válida de dos celdas iguales
            System.out.println("aceptado: " + d);
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }
    }
}
