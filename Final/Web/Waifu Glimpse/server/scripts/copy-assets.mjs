import { cpSync, rmSync } from "node:fs";
for (const dir of ["views", "public"]) {
    rmSync(`dist/${dir}`, { recursive: true, force: true });
    cpSync(`src/${dir}`, `dist/${dir}`, { recursive: true });
}
