import java.nio.file.Path;
import org.ofdrw.converter.export.PDFExporter;

class OfdToPdf {
    public static void main(String[] args) throws Exception {
        try (PDFExporter writer = new PDFExporter(Path.of(args[0]), Path.of(args[1]))) {
            writer.export();
            System.out.println(writer.getFontSubstitutionCount());
        }
    }
}
