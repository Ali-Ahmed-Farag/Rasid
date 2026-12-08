using Rasid.Domain.Common;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Tests;

public class ScanEntityTests
{
    private static readonly DateTime Now = new(2026, 12, 8, 10, 0, 0, DateTimeKind.Utc);
    private static readonly DateTime Deadline = Now.AddSeconds(28);

    private static Scan NewText() => Scan.Create(Guid.NewGuid(), InputType.Text, "hello", null, Now, Deadline);

    // ---------- الإنشاء ----------

    [Fact]
    public void Create_text_starts_pending_with_the_content_and_deadline()
    {
        var userId = Guid.NewGuid();

        var scan = Scan.Create(userId, InputType.Text, "hello", null, Now, Deadline);

        scan.UserId.Should().Be(userId);
        scan.InputType.Should().Be(InputType.Text);
        scan.Status.Should().Be(ScanStatus.Pending);
        scan.Content.Should().Be("hello");
        scan.TempFileRef.Should().BeNull();
        scan.DeadlineAt.Should().Be(Deadline);
        scan.CreatedAt.Should().Be(Now);
        scan.CompletedAt.Should().BeNull();
        scan.ErrorCode.Should().BeNull();
        scan.Id.Should().NotBe(Guid.Empty);
        scan.IsFinished.Should().BeFalse();
    }

    [Fact]
    public void Create_link_keeps_the_url_as_content()
    {
        var scan = Scan.Create(Guid.NewGuid(), InputType.Link, "https://example.com", null, Now, Deadline);

        scan.InputType.Should().Be(InputType.Link);
        scan.Content.Should().Be("https://example.com");
    }

    [Fact]
    public void Create_image_keeps_the_temp_file_and_no_content()
    {
        var scan = Scan.Create(Guid.NewGuid(), InputType.Image, null, "tmp-ref", Now, Now.AddSeconds(85));

        scan.InputType.Should().Be(InputType.Image);
        scan.TempFileRef.Should().Be("tmp-ref");
        scan.Content.Should().BeNull();
    }

    [Theory]
    [InlineData(InputType.Text, null)]
    [InlineData(InputType.Text, "")]
    [InlineData(InputType.Text, "   ")]
    [InlineData(InputType.Link, null)]
    public void Create_text_or_link_without_content_is_rejected(InputType type, string? content)
    {
        Action act = () => Scan.Create(Guid.NewGuid(), type, content, null, Now, Deadline);

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Create_image_without_a_temp_file_is_rejected()
    {
        Action act = () => Scan.Create(Guid.NewGuid(), InputType.Image, null, null, Now, Deadline);

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Create_image_with_text_content_is_rejected()
    {
        Action act = () => Scan.Create(Guid.NewGuid(), InputType.Image, "text", "tmp-ref", Now, Deadline);

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData(0)]
    [InlineData(-5)]
    public void Create_with_a_deadline_not_after_creation_is_rejected(int secondsAfterNow)
    {
        Action act = () => Scan.Create(Guid.NewGuid(), InputType.Text, "hello", null, Now, Now.AddSeconds(secondsAfterNow));

        act.Should().Throw<ArgumentException>();
    }

    // ---------- الحالات ----------

    [Fact]
    public void Happy_path_pending_processing_completed_records_the_completion_time()
    {
        var scan = NewText();

        scan.StartProcessing();
        scan.Status.Should().Be(ScanStatus.Processing);

        scan.Complete(Now.AddSeconds(5));

        scan.Status.Should().Be(ScanStatus.Completed);
        scan.CompletedAt.Should().Be(Now.AddSeconds(5));
        scan.IsFinished.Should().BeTrue();
        scan.Content.Should().Be("hello", "الفحص المكتمل بيحتفظ بمحتواه (الاحتفاظ يدوي في v1)");
    }

    [Fact]
    public void Complete_straight_from_pending_is_rejected()
    {
        var scan = NewText();

        Action act = () => scan.Complete(Now);

        act.Should().Throw<InvalidStateTransitionException>();
        scan.Status.Should().Be(ScanStatus.Pending);
    }

    [Fact]
    public void Fail_clears_the_content_and_the_file_and_keeps_the_error_code()
    {
        var scan = Scan.Create(Guid.NewGuid(), InputType.Image, null, "tmp-ref", Now, Now.AddSeconds(85));
        scan.StartProcessing();

        scan.Fail("ai_timeout");

        scan.Status.Should().Be(ScanStatus.Failed);
        scan.ErrorCode.Should().Be("ai_timeout");
        scan.Content.Should().BeNull();
        scan.TempFileRef.Should().BeNull();
        scan.CompletedAt.Should().BeNull();
        scan.IsFinished.Should().BeTrue();
    }

    [Fact]
    public void Fail_is_allowed_from_pending_too()
    {
        var scan = NewText();

        scan.Fail("ai_timeout");

        scan.Status.Should().Be(ScanStatus.Failed);
        scan.Content.Should().BeNull();
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    public void Fail_without_an_error_code_is_rejected(string? code)
    {
        var scan = NewText();

        Action act = () => scan.Fail(code!);

        act.Should().Throw<ArgumentException>();
        scan.Status.Should().Be(ScanStatus.Pending);
    }

    [Fact]
    public void Fail_with_a_too_long_error_code_is_rejected()
    {
        var scan = NewText();

        Action act = () => scan.Fail(new string('x', Scan.MaxErrorCodeLength + 1));

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void Cancel_works_from_pending_and_processing_and_clears_the_input(bool processing)
    {
        var scan = NewText();

        if (processing)
        {
            scan.StartProcessing();
        }

        scan.Cancel();

        scan.Status.Should().Be(ScanStatus.Cancelled);
        scan.Content.Should().BeNull();
        scan.TempFileRef.Should().BeNull();
        scan.CompletedAt.Should().BeNull();
        scan.IsFinished.Should().BeTrue();
    }

    [Fact]
    public void A_late_result_after_cancel_is_rejected()
    {
        var scan = NewText();
        scan.StartProcessing();
        scan.Cancel();

        Action complete = () => scan.Complete(Now.AddSeconds(3));
        Action fail = () => scan.Fail("internal_error");
        Action start = () => scan.StartProcessing();

        complete.Should().Throw<InvalidStateTransitionException>();
        fail.Should().Throw<InvalidStateTransitionException>();
        start.Should().Throw<InvalidStateTransitionException>();
        scan.Status.Should().Be(ScanStatus.Cancelled);
    }

    [Fact]
    public void Cancel_after_completion_is_rejected_and_keeps_the_result_state()
    {
        var scan = NewText();
        scan.StartProcessing();
        scan.Complete(Now.AddSeconds(4));

        Action act = () => scan.Cancel();

        act.Should().Throw<InvalidStateTransitionException>();
        scan.Status.Should().Be(ScanStatus.Completed);
        scan.CompletedAt.Should().Be(Now.AddSeconds(4));
    }

    [Fact]
    public void Cancelling_twice_is_the_services_job_the_entity_rejects_it()
    {
        var scan = NewText();
        scan.Cancel();

        Action act = () => scan.Cancel();

        act.Should().Throw<InvalidStateTransitionException>();
    }

    [Fact]
    public void A_failed_scan_never_goes_back_to_processing()
    {
        var scan = NewText();
        scan.Fail("ai_unavailable");

        Action act = () => scan.StartProcessing();

        act.Should().Throw<InvalidStateTransitionException>();
    }

    // ---------- الـ deadline ----------

    [Fact]
    public void IsPastDeadline_is_strict()
    {
        var scan = NewText();

        scan.IsPastDeadline(Deadline.AddTicks(-1)).Should().BeFalse();
        scan.IsPastDeadline(Deadline).Should().BeFalse();
        scan.IsPastDeadline(Deadline.AddTicks(1)).Should().BeTrue();
    }
}