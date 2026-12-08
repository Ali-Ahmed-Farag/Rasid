using Rasid.Domain.Common;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Tests;

public class ScanJobEntityTests
{
    private static readonly DateTime Now = new(2026, 12, 8, 10, 0, 0, DateTimeKind.Utc);

    private static ScanJob NewJob(string? tempFileRef = null) => ScanJob.Create(Guid.NewGuid(), tempFileRef, Now);

    [Fact]
    public void Create_starts_queued_and_ready_to_be_claimed_now()
    {
        var scanId = Guid.NewGuid();

        var job = ScanJob.Create(scanId, "tmp-ref", Now);

        job.ScanId.Should().Be(scanId);
        job.State.Should().Be(JobState.Queued);
        job.AttemptCount.Should().Be(0);
        job.NextAttemptAt.Should().Be(Now);
        job.LeaseUntil.Should().BeNull();
        job.WorkerId.Should().BeNull();
        job.LastErrorCode.Should().BeNull();
        job.TempFileRef.Should().Be("tmp-ref");
        job.CreatedAt.Should().Be(Now);
        job.UpdatedAt.Should().Be(Now);
        job.IsFinished.Should().BeFalse();
        job.Id.Should().NotBe(Guid.Empty);
    }

    [Fact]
    public void Cancel_a_queued_job_clears_the_file_and_reports_a_change()
    {
        var job = NewJob("tmp-ref");

        var changed = job.Cancel(Now.AddSeconds(2));

        changed.Should().BeTrue();
        job.State.Should().Be(JobState.Cancelled);
        job.TempFileRef.Should().BeNull();
        job.UpdatedAt.Should().Be(Now.AddSeconds(2));
        job.IsFinished.Should().BeTrue();
    }

    [Fact]
    public void Cancel_twice_is_a_no_op_the_second_time()
    {
        var job = NewJob();
        job.Cancel(Now.AddSeconds(1));

        var changed = job.Cancel(Now.AddSeconds(9));

        changed.Should().BeFalse();
        job.State.Should().Be(JobState.Cancelled);
        job.UpdatedAt.Should().Be(Now.AddSeconds(1));
    }

    [Fact]
    public void Complete_is_rejected_unless_the_job_is_running()
    {
        var job = NewJob();

        Action act = () => job.Complete(Now.AddSeconds(3));

        var exception = act.Should().Throw<InvalidStateTransitionException>().Which;

        exception.Entity.Should().Be("ScanJob");
        exception.From.Should().Be("Queued");
        exception.To.Should().Be("Completed");
        job.State.Should().Be(JobState.Queued);
    }

    [Fact]
    public void Fail_a_queued_job_records_the_error_code()
    {
        var job = NewJob("tmp-ref");

        job.Fail("ai_timeout", Now.AddSeconds(30));

        job.State.Should().Be(JobState.Failed);
        job.LastErrorCode.Should().Be("ai_timeout");
        job.TempFileRef.Should().BeNull();
        job.UpdatedAt.Should().Be(Now.AddSeconds(30));
    }

    [Fact]
    public void A_cancelled_job_cannot_be_failed_afterwards()
    {
        var job = NewJob();
        job.Cancel(Now.AddSeconds(1));

        Action act = () => job.Fail("internal_error", Now.AddSeconds(2));

        act.Should().Throw<InvalidStateTransitionException>();
        job.State.Should().Be(JobState.Cancelled);
        job.LastErrorCode.Should().BeNull();
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    public void Fail_without_an_error_code_is_rejected(string? code)
    {
        var job = NewJob();

        Action act = () => job.Fail(code!, Now);

        act.Should().Throw<ArgumentException>();
        job.State.Should().Be(JobState.Queued);
    }

    [Fact]
    public void Fail_with_a_too_long_error_code_is_rejected()
    {
        var job = NewJob();

        Action act = () => job.Fail(new string('x', ScanJob.MaxErrorCodeLength + 1), Now);

        act.Should().Throw<ArgumentException>();
    }
}