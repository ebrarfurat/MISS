using Microsoft.EntityFrameworkCore;
using Tubitak.Api.Models;

namespace Tubitak.Api.Data;

public sealed class AppDbContext : DbContext
{
    public AppDbContext(
        DbContextOptions<AppDbContext> options
    ) : base(options)
    {
    }

    // Veritabanı tabloları
    public DbSet<Medicine> Medicines => Set<Medicine>();

    public DbSet<InventoryLot> InventoryLots =>
        Set<InventoryLot>();

    public DbSet<Scenario> Scenarios =>
        Set<Scenario>();

    public DbSet<AnalysisRun> AnalysisRuns =>
        Set<AnalysisRun>();

    public DbSet<ForecastResult> ForecastResults =>
        Set<ForecastResult>();

    public DbSet<SimulationResult> SimulationResults =>
        Set<SimulationResult>();

    public DbSet<PolicyResult> PolicyResults =>
        Set<PolicyResult>();

    public DbSet<PlanningResult> PlanningResults =>
        Set<PlanningResult>();

    protected override void OnModelCreating(
        ModelBuilder modelBuilder
    )
    {
        base.OnModelCreating(modelBuilder);

        ConfigureMedicines(modelBuilder);
        ConfigureInventoryLots(modelBuilder);
        ConfigureScenarios(modelBuilder);
        ConfigureAnalysisRuns(modelBuilder);
        ConfigureForecastResults(modelBuilder);
        ConfigureSimulationResults(modelBuilder);
        ConfigurePolicyResults(modelBuilder);
        ConfigurePlanningResults(modelBuilder);
    }

    // İlaç tablosunun yapılandırılması
    private static void ConfigureMedicines(
        ModelBuilder modelBuilder
    )
    {
        var entity = modelBuilder.Entity<Medicine>();

        entity.HasKey(x => x.Id);
        // Mevcut ve yeni ürünler varsayılan olarak aktiftir.
        entity.Property(x => x.IsDeleted)
            .HasDefaultValue(false);

        entity.HasIndex(x => x.SkuId)
            .IsUnique();

        entity.Property(x => x.SkuId)
            .IsRequired()
            .HasMaxLength(50);

        entity.Property(x => x.Name)
            .IsRequired()
            .HasMaxLength(200);

        entity.Property(x => x.DemandProfile)
            .IsRequired()
            .HasMaxLength(50);

        entity.Property(x => x.ShelfLifeClass)
            .IsRequired()
            .HasMaxLength(50);

        entity.Property(x => x.CostClass)
            .IsRequired()
            .HasMaxLength(50);

        entity.Property(x => x.Criticality)
            .IsRequired()
            .HasMaxLength(50);
    }

    // Başlangıç stok lotlarının yapılandırılması
    private static void ConfigureInventoryLots(
        ModelBuilder modelBuilder
    )
    {
        var entity = modelBuilder.Entity<InventoryLot>();

        entity.HasKey(x => x.Id);

        entity.Property(x => x.LotId)
            .IsRequired()
            .HasMaxLength(100);

        entity.Property(x => x.ScenarioId)
            .IsRequired()
            .HasMaxLength(10);

        // Aynı ilaç ve senaryoya ait lot kimliği tekrar edemez.
        entity.HasIndex(x => new
        {
            x.MedicineId,
            x.ScenarioId,
            x.LotId
        }).IsUnique();

        // İlaç ve lot arasındaki bire-çok ilişki
        entity.HasOne(x => x.Medicine)
            .WithMany(x => x.InventoryLots)
            .HasForeignKey(x => x.MedicineId)
            .OnDelete(DeleteBehavior.Restrict);

        // Senaryo ve lot arasındaki bire-çok ilişki
        entity.HasOne(x => x.Scenario)
            .WithMany()
            .HasForeignKey(x => x.ScenarioId)
            .OnDelete(DeleteBehavior.Restrict);

        // Stok ve tarih bütünlüğü
        entity.ToTable("InventoryLots", table =>
        {
            table.HasCheckConstraint(
                "CK_InventoryLots_Quantity",
                "Quantity >= 0"
            );

            table.HasCheckConstraint(
                "CK_InventoryLots_Dates",
                "ExpiryDate >= ArrivalDate"
            );
        });
    }

    // Deney senaryolarının yapılandırılması
    private static void ConfigureScenarios(
        ModelBuilder modelBuilder
    )
    {
        var entity = modelBuilder.Entity<Scenario>();

        entity.HasKey(x => x.Id);

        entity.Property(x => x.Id)
            .HasMaxLength(10);

        entity.Property(x => x.Name)
            .IsRequired()
            .HasMaxLength(100);

        entity.Property(x => x.Description)
            .IsRequired()
            .HasMaxLength(500);

        // Bilimsel deneylerde kullanılan dört senaryo
        entity.HasData(
            new Scenario
            {
                Id = "S1",
                Name = "Temel Senaryo",
                Description = "Temel deney koşulları."
            },
            new Scenario
            {
                Id = "S2",
                Name = "Ani Talep Artışı",
                Description = "Talebin geçici olarak artması."
            },
            new Scenario
            {
                Id = "S3",
                Name = "Uzayan Tedarik Süresi",
                Description = "Tedarik sürelerinin uzaması."
            },
            new Scenario
            {
                Id = "S4",
                Name = "Kısalan Raf Ömrü",
                Description = "Ürünlerin raf ömrünün kısalması."
            }
        );
    }

    // Ana analiz kayıtlarının yapılandırılması
    private static void ConfigureAnalysisRuns(
        ModelBuilder modelBuilder
    )
    {
        var entity = modelBuilder.Entity<AnalysisRun>();

        entity.HasKey(x => x.Id);

        entity.Property(x => x.Status)
            .IsRequired()
            .HasMaxLength(30);

        entity.Property(x => x.ForecastModel)
            .IsRequired()
            .HasMaxLength(50);

        entity.Property(x => x.ForecastSource)
            .IsRequired()
            .HasMaxLength(10);

        entity.Property(x => x.InputSnapshotJson)
            .IsRequired();

        entity.HasIndex(x => x.CreatedAtUtc);

        // İlaç ve analiz arasındaki ilişki
        entity.HasOne(x => x.Medicine)
            .WithMany()
            .HasForeignKey(x => x.MedicineId)
            .OnDelete(DeleteBehavior.Restrict);

        // Senaryo ve analiz arasındaki ilişki
        entity.HasOne(x => x.Scenario)
            .WithMany()
            .HasForeignKey(x => x.ScenarioId)
            .OnDelete(DeleteBehavior.Restrict);

        entity.ToTable("AnalysisRuns", table =>
        {
            table.HasCheckConstraint(
                "CK_AnalysisRuns_ReplicationId",
                "ReplicationId BETWEEN 1 AND 30"
            );

            table.HasCheckConstraint(
                "CK_AnalysisRuns_SimulationDays",
                "SimulationDays BETWEEN 1 AND 365"
            );
        });
    }

    // Talep tahmini sonuçlarının yapılandırılması
    private static void ConfigureForecastResults(
        ModelBuilder modelBuilder
    )
    {
        var entity = modelBuilder.Entity<ForecastResult>();

        entity.HasKey(x => x.Id);

        entity.Property(x => x.Model)
            .IsRequired()
            .HasMaxLength(50);

        entity.HasIndex(x => new
        {
            x.AnalysisRunId,
            x.Model,
            x.OriginDate,
            x.Date
        }).IsUnique();

        entity.HasOne(x => x.AnalysisRun)
            .WithMany(x => x.ForecastResults)
            .HasForeignKey(x => x.AnalysisRunId)
            .OnDelete(DeleteBehavior.Cascade);

        entity.ToTable("ForecastResults", table =>
        {
            table.HasCheckConstraint(
                "CK_ForecastResults_PredictedDemand",
                "PredictedDemand >= 0"
            );

            table.HasCheckConstraint(
                "CK_ForecastResults_HorizonDay",
                "HorizonDay > 0"
            );
        });
    }

    // Günlük simülasyon sonuçlarının yapılandırılması
    private static void ConfigureSimulationResults(
        ModelBuilder modelBuilder
    )
    {
        var entity = modelBuilder.Entity<SimulationResult>();

        entity.HasKey(x => x.Id);

        entity.Property(x => x.Policy)
            .IsRequired()
            .HasMaxLength(100);

        entity.HasIndex(x => new
        {
            x.AnalysisRunId,
            x.Policy,
            x.Date
        }).IsUnique();

        entity.HasOne(x => x.AnalysisRun)
            .WithMany(x => x.SimulationResults)
            .HasForeignKey(x => x.AnalysisRunId)
            .OnDelete(DeleteBehavior.Cascade);
    }

    // Politika performans sonuçlarının yapılandırılması
    private static void ConfigurePolicyResults(
        ModelBuilder modelBuilder
    )
    {
        var entity = modelBuilder.Entity<PolicyResult>();

        entity.HasKey(x => x.Id);

        entity.Property(x => x.Policy)
            .IsRequired()
            .HasMaxLength(100);

        entity.HasIndex(x => new
        {
            x.AnalysisRunId,
            x.Policy
        }).IsUnique();

        entity.HasOne(x => x.AnalysisRun)
            .WithMany(x => x.PolicyResults)
            .HasForeignKey(x => x.AnalysisRunId)
            .OnDelete(DeleteBehavior.Cascade);
    }

    // MIP planlama sonuçlarının yapılandırılması
    private static void ConfigurePlanningResults(
        ModelBuilder modelBuilder
    )
    {
        var entity = modelBuilder.Entity<PlanningResult>();

        entity.HasKey(x => x.Id);

        entity.Property(x => x.Status)
            .IsRequired()
            .HasMaxLength(50);

        entity.HasIndex(x => new
        {
            x.AnalysisRunId,
            x.PlanningDate
        }).IsUnique();

        entity.HasOne(x => x.AnalysisRun)
            .WithMany(x => x.PlanningResults)
            .HasForeignKey(x => x.AnalysisRunId)
            .OnDelete(DeleteBehavior.Cascade);
    }
}