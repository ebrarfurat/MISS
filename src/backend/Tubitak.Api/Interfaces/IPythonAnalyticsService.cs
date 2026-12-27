using System.Threading;
using System.Threading.Tasks;
using Tubitak.Api.DTOs;

namespace Tubitak.Api.Interfaces;

public interface IPythonAnalyticsService
{
    Task<AnalysisResponseDto> RunAnalysisAsync(
        AnalysisRequestDto request,
        CancellationToken cancellationToken = default
    );
}