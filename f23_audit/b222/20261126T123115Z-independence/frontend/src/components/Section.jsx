import Hero from "./Hero.jsx";
import Features from "./Features.jsx";
import Steps from "./Steps.jsx";
import Faq from "./Faq.jsx";
import Quotes from "./Quotes.jsx";
import CallToAction from "./CallToAction.jsx";
import Split from "./Split.jsx";
import Stats from "./Stats.jsx";
import Products from "./Products.jsx";
import Articles from "./Articles.jsx";
import Modules from "./Modules.jsx";
import Releases from "./Releases.jsx";
import ContactForm from "./ContactForm.jsx";
import Newsletter from "./Newsletter.jsx";
import Article from "./Article.jsx";
import Topics from "./Topics.jsx";
import CodeBlock from "./CodeBlock.jsx";
import Pager from "./Pager.jsx";
import Collections from "./Collections.jsx";
import ProductDetail from "./ProductDetail.jsx";

// Every content kind the brief can emit has exactly one renderer. A kind without a
// renderer fails generation, so this table is the contract between the two stages.
const RENDERERS = {
  hero: Hero,
  features: Features,
  steps: Steps,
  faq: Faq,
  quotes: Quotes,
  cta: CallToAction,
  split: Split,
  stats: Stats,
  products: Products,
  articles: Articles,
  modules: Modules,
  releases: Releases,
  contact: ContactForm,
  newsletter: Newsletter,
  article: Article,
  topics: Topics,
  code: CodeBlock,
  pager: Pager,
  collections: Collections,
  product: ProductDetail,
};

export default function Section({ section, index }) {
  const Renderer = RENDERERS[section.kind];
  if (!Renderer) {
    return null;
  }
  return <Renderer section={section} index={index} />;
}
