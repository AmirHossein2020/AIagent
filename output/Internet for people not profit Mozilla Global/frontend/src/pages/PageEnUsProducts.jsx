import PageLayout from "../components/PageLayout.jsx";
import { pageForRoute } from "../site.js";

// Page page-en-us-products of the plan. The component asks site.js for whichever page the
// current route resolves to, so it always renders the plan's own data for it.
export default function PageEnUsProducts({ route }) {
  return <PageLayout page={pageForRoute(route)} route={route} />;
}
