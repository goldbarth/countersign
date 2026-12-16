using Countersign.Api.Data;
using FastEndpoints;
using FluentValidation;

namespace Countersign.Api.Dictations;

public sealed record CreateDictationRequest(string? Text);

public sealed class CreateDictationValidator : Validator<CreateDictationRequest>
{
    // Also rejects text that is only whitespace.
    public CreateDictationValidator() =>
        RuleFor(request => request.Text).NotEmpty().WithMessage("The dictation is empty.");
}

/// <summary>Only stores the dictation. The extraction runs later, in the background.</summary>
public sealed class CreateDictationEndpoint(AppDbContext database)
    : Endpoint<CreateDictationRequest, DictationSummary>
{
    public override void Configure()
    {
        Post("/dictations");
        AllowAnonymous();
    }

    public override async Task HandleAsync(CreateDictationRequest req, CancellationToken ct)
    {
        var dictation = new Dictation { Text = req.Text!, CreatedAt = DateTimeOffset.UtcNow };
        database.Dictations.Add(dictation);
        await database.SaveChangesAsync(ct);

        HttpContext.Response.Headers.Location = $"/dictations/{dictation.Id}";
        await Send.ResponseAsync(
            new DictationSummary(
                dictation.Id,
                dictation.Status,
                dictation.CreatedAt,
                dictation.ReviewedAt,
                dictation.Text.Length > 160
                    ? dictation.Text[..160]
                    : dictation.Text,
                SuggestionCount: null,
                CloseReviewCount: null,
                IsTest: false),
            StatusCodes.Status202Accepted,
            ct);
    }
}
