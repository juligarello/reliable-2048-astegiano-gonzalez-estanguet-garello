import ar.edu.unrc.game2048.Cell;

public class PruebaCell {
    public static void main(String[] args) {
        // Caso 1: Valor 1 (potencia de dos matemática 2^0, rechazado en original, aceptado en mutante)
        try {
            Cell c = new Cell(1);
            System.out.println("Cell(1) creado: " + c.getValue());
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }

        // Caso 2: Valor 2 (válido en ambos)
        try {
            Cell c = new Cell(2);
            System.out.println("Cell(2) creado: " + c.getValue());
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }

        // Caso 3: Valor 3 (inválido en ambos)
        try {
            Cell c = new Cell(3);
            System.out.println("Cell(3) creado: " + c.getValue());
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }
    }
}
