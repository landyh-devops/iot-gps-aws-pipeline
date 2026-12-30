output "table_name" {
  value = aws_dynamodb_table.gps.name
}

output "lambda_name" {
  value = aws_lambda_function.gps.function_name
}
