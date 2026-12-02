import * as users from "./database/users";
import { hashPassword } from "./auth/password";

export function seedReviewer(): void {
    const username = process.env.REVIEWER_USERNAME ?? "reviewer";
    const password = process.env.REVIEWER_PASSWORD;
    if (!password) {
        console.warn("[seed] REVIEWER_PASSWORD not set — reviewer account not seeded");
        return;
    }
    if (!users.findByUsername(username)) {
        users.create(username, hashPassword(password));
        console.log(`[seed] created reviewer account "${username}"`);
    }
}
