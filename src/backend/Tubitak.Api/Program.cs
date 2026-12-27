using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Tubitak.Api.Data;
using Tubitak.Api.Interfaces;
using Tubitak.Api.Options;
using Tubitak.Api.Services;

var builder = WebApplication.CreateBuilder(args);

// Controller servislerini kaydeder.
builder.Services.AddControllers();

// OpenAPI desteğini ekler.
builder.Services.AddOpenApi();

// SQLite bağlantı ayarlarını alır.
string connectionString =
    builder.Configuration.GetConnectionString(
        "DefaultConnection"
    )
    ?? throw new InvalidOperationException(
        "Database connection string was not found."
    );

// Veritabanı dosyasının konumunu sabitler.
var sqliteConnection = new SqliteConnectionStringBuilder(
    connectionString
);

sqliteConnection.DataSource = Path.GetFullPath(
    sqliteConnection.DataSource,
    builder.Environment.ContentRootPath
);

// Entity Framework Core ve SQLite bağlantısını kaydeder.
builder.Services.AddDbContext<AppDbContext>(options =>
    options.UseSqlite(sqliteConnection.ToString())
);

// Python yapılandırmasını kaydeder.
builder.Services.Configure<PythonOptions>(
    builder.Configuration.GetSection(
        PythonOptions.SectionName
    )
);

// Python analitik servisini kaydeder.
builder.Services.AddScoped<
    IPythonAnalyticsService,
    PythonAnalyticsService
>();

// Ürün yönetim servisini kaydeder.
builder.Services.AddScoped<
    IMedicineService,
    MedicineService
>();

// Stok yönetim servisini kaydeder.
builder.Services.AddScoped<
    IInventoryService,
    InventoryService
>();

var app = builder.Build();

if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();
}

// Varsayılan başlangıç dosyasını belirler.
app.UseDefaultFiles();

// React uygulamasının statik dosyalarını sunar.
app.UseStaticFiles();

app.UseAuthorization();

// API endpoint'lerini yayınlar.
app.MapControllers();

app.Run();