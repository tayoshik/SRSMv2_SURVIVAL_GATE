public class Longdep4 {
    public static void main(String[] args) {
  long wsA = 12345L;
  String wsFiller40 = "XXXX";
  String wsSink = "";
  long wsB = 54321L;
  long wsResult = 0L;

  wsSink = wsFiller40;
  wsResult = (wsB + wsA);
  System.out.println(String.format("%06d", wsResult));
    }
}
