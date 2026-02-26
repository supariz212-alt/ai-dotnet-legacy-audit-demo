using System;
using System.Collections.Generic;
using System.Data.SqlClient;
using System.Web.Mvc;

namespace LegacyApp.Controllers
{
    public class CustomerController : Controller
    {
        // ❌ Hardcoded connection string directly in controller
        private readonly string _connStr = "Server=PROD-SQL01;Database=CustomerDB;User Id=sa;Password=P@ssw0rd123;";

        // ❌ Business logic + data access + validation all in one method
        public ActionResult GetCustomerOrders(int customerId)
        {
            var results = new List<dynamic>();

            // ❌ Raw SQL inside controller action
            using (var conn = new SqlConnection(_connStr))
            {
                conn.Open();
                var cmd = new SqlCommand(
                    $"SELECT o.OrderId, o.Total, o.Date, c.Name, c.Email FROM Orders o " +
                    $"JOIN Customers c ON c.CustomerId = o.CustomerId " +
                    $"WHERE c.CustomerId = {customerId} AND o.IsDeleted = 0", conn); // ❌ SQL injection risk

                var reader = cmd.ExecuteReader();
                while (reader.Read())
                {
                    results.Add(new {
                        OrderId = reader["OrderId"],
                        Total = reader["Total"],
                        Date = reader["Date"],
                        CustomerName = reader["Name"],
                        Email = reader["Email"]
                    });
                }
            }

            // ❌ Duplicate validation logic (also exists in InvoiceController)
            if (results.Count == 0)
            {
                ViewBag.Message = "No orders found";
                return View("Empty");
            }

            return View(results);
        }

        // ❌ Same email validation duplicated across multiple controllers
        public ActionResult UpdateCustomerEmail(int customerId, string email)
        {
            if (string.IsNullOrEmpty(email) || !email.Contains("@") || email.Length > 255)
            {
                ViewBag.Error = "Invalid email";
                return View("Error");
            }

            using (var conn = new SqlConnection(_connStr))
            {
                conn.Open();
                var cmd = new SqlCommand(
                    $"UPDATE Customers SET Email = '{email}', UpdatedAt = GETDATE() WHERE CustomerId = {customerId}", conn);
                cmd.ExecuteNonQuery();
            }

            // ❌ Business rules hardcoded here
            if (email.EndsWith("@vip-domain.com"))
            {
                using (var conn = new SqlConnection(_connStr))
                {
                    conn.Open();
                    var cmd = new SqlCommand(
                        $"UPDATE Customers SET Tier = 'VIP', DiscountRate = 0.20 WHERE CustomerId = {customerId}", conn);
                    cmd.ExecuteNonQuery();
                }
            }

            return RedirectToAction("Index");
        }

        // ❌ N+1 query pattern
        public ActionResult GetAllCustomersWithOrders()
        {
            var customers = new List<dynamic>();

            using (var conn = new SqlConnection(_connStr))
            {
                conn.Open();
                var cmd = new SqlCommand("SELECT CustomerId, Name, Email FROM Customers WHERE IsActive = 1", conn);
                var reader = cmd.ExecuteReader();

                while (reader.Read())
                {
                    var custId = (int)reader["CustomerId"];
                    // ❌ Opens new connection per customer row
                    using (var innerConn = new SqlConnection(_connStr))
                    {
                        innerConn.Open();
                        var innerCmd = new SqlCommand(
                            $"SELECT COUNT(*) FROM Orders WHERE CustomerId = {custId}", innerConn);
                        var count = (int)innerCmd.ExecuteScalar();

                        customers.Add(new {
                            Id = custId,
                            Name = reader["Name"],
                            Email = reader["Email"],
                            OrderCount = count
                        });
                    }
                }
            }

            return View(customers);
        }
    }
}
