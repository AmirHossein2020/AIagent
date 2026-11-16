import { SITE } from "../site.js";
import PageLayout from "../components/PageLayout.jsx";

// Page "contact" of this site. The page reads its own record from the brief's
// data module, so the component, the route and the copy cannot disagree.
export default function PageContact() {
  const page = SITE.pages.find((entry) => entry.id === "contact");
  return <PageLayout page={page} />;
}
