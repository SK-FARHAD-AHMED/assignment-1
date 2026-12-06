import "@fontsource/playfair-display/700.css";
import "@fontsource/eb-garamond/400.css";
import "@fontsource/eb-garamond/400-italic.css";
import "@fontsource/special-elite/400.css";
import { continueRender, delayRender } from "remotion";

const handle = delayRender("Loading fonts");
Promise.all([
  document.fonts.load("700 40px 'Playfair Display'"),
  document.fonts.load("400 40px 'EB Garamond'"),
  document.fonts.load("italic 400 40px 'EB Garamond'"),
  document.fonts.load("400 40px 'Special Elite'"),
]).then(() => continueRender(handle));
