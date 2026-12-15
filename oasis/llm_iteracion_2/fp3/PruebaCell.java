import ar.edu.unrc.game2048.Cell;

public class PruebaCell {

    public static void main(String[] args) {
        // Caso 0: valor válido (cero)
        try {
            Cell c0 = new Cell(0);
            System.out.println(c0);
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }

        // Caso 2: valor válido (potencia de dos >= 2)
        try {
            Cell c2 = new Cell(2);
            System.out.println(c2);
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }

        // Caso 1: valor que es potencia de dos pero menor que 2 (1)
        // Según la documentación es válido, pero el código lo rechaza.
        try {
            Cell c1 = new Cell(1);
            System.out.println(c1);
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }

        // Caso -1: valor negativo
        try {
            Cell cn = new Cell(-1);
            System.out.println(cn);
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }

        // Caso 3: valor no potencia de dos (3)
        try {
            Cell c3 = new Cell(3);
            System.out.println(c3);
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }
    }
}
