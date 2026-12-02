export type Task = () => Promise<void>;
export type QueueStats = {
  pending: number;
  running: number;
  processed: number;
  failed: number;
};
export class BoundedQueue {
  private running = 0;
  private processed = 0;
  private failed = 0;
  private readonly waiting: Task[] = [];
  constructor(
    private readonly concurrency: number,
    private readonly maxPending: number,
  ) {}
  enqueue(task: Task): boolean {
    if (this.waiting.length >= this.maxPending) return false;
    this.waiting.push(task);
    this.pump();
    return true;
  }
  private pump(): void {
    while (this.running < this.concurrency) {
      const task = this.waiting.shift();
      if (!task) break;
      this.running++;
      void this.run(task);
    }
  }
  private async run(task: Task): Promise<void> {
    try {
      await task();
      this.processed++;
    } catch (err) {
      this.failed++;
      console.error(
        "[reviewer] job failed:",
        err instanceof Error ? err.message : err,
      );
    } finally {
      this.running--;
      this.pump();
    }
  }
  stats(): QueueStats {
    return {
      pending: this.waiting.length,
      running: this.running,
      processed: this.processed,
      failed: this.failed,
    };
  }
}
