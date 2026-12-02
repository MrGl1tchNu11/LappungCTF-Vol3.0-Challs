import { REVIEW_CONCURRENCY, REVIEW_MAX_PENDING } from "../config.ts";
import { type Visitor, playwrightVisitor } from "./browser.ts";
import { BoundedQueue, type QueueStats } from "./queue.ts";
import { createReviewerSession, revokeReviewerSession } from "./session.ts";
export class Reviewer {
  private readonly queue: BoundedQueue;
  constructor(
    private readonly visit: Visitor = playwrightVisitor,
    concurrency: number = REVIEW_CONCURRENCY,
    maxPending: number = REVIEW_MAX_PENDING,
  ) {
    this.queue = new BoundedQueue(concurrency, maxPending);
  }
  enqueueReview(messageId: string): boolean {
    return this.queue.enqueue(async () => {
      const session = createReviewerSession();
      try {
        await this.visit(`/review/${messageId}`, session.token);
      } finally {
        revokeReviewerSession(session.token);
      }
    });
  }
  stats(): QueueStats {
    return this.queue.stats();
  }
}
