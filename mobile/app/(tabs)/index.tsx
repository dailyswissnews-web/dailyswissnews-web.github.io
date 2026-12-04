import { latest } from "../../src/api";
import { Feed } from "../../src/ui";

export default function Home() {
  return <Feed load={latest} />;
}
