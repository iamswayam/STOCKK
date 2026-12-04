import { render } from "preact";
import "./theme";
import { App } from "./App";

const root = document.getElementById("app");
if (!root) throw new Error("Missing application root.");
render(<App />, root);
