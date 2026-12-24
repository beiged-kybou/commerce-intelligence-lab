/** Build settings. The dashboard is a static site that reads prepared result files. */
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({ plugins: [react()] });
