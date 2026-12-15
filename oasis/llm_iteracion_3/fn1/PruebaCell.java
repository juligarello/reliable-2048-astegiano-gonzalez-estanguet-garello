import ar.edu.unrc.game2048.Cell;

public class PruebaCell {
    public static void main(String[] args) {
        Cell empty1 = Cell.EMPTY;
        Cell empty2 = Cell.EMPTY;

        System.out.println("canMergeWith(EMPTY, EMPTY): " + empty1.canMergeWith(empty2));

        try {
            Cell merged = empty1.mergeWith(empty2);
            System.out.println("mergeWith(EMPTY, EMPTY) result: " + merged);
            System.out.println("mergeWith(EMPTY, EMPTY) value: " + merged.getValue());
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }
    }
}
