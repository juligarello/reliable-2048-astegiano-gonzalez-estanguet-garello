import ar.edu.unrc.game2048.Cell;

public class PruebaCell {
    public static void main(String[] args) {
        Cell dos = new Cell(2);
        Cell dos2 = new Cell(2);
        Cell cuatro = new Cell(4);
        Cell vacia = new Cell(0);
        System.out.println(dos.canMergeWith(dos2));
        System.out.println(dos.canMergeWith(cuatro));
        System.out.println(vacia.canMergeWith(dos));
        System.out.println(vacia.canMergeWith(new Cell(0)));
        try {
            System.out.println(dos.mergeWith(dos2));
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }
        try {
            System.out.println(dos.mergeWith(cuatro));
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }
        try {
            System.out.println(vacia.mergeWith(new Cell(0)));
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }
    }
}
