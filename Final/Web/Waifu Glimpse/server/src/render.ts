import type { Response } from "express";

export function render404(res: Response): void {
    res.status(404).render("layout", {
        title: "Not found · WaifuGlimpse",
        page: "",
        pageCss: null,
        body: "pages/404",
    });
}
