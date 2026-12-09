import { latest } from "../../src/api";
import { AdFrame } from "../../src/ads";
import { Feed } from "../../src/ui";

export default function Home() {
  return <AdFrame><Feed load={latest} searchable /></AdFrame>;
}
