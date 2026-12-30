variable "region" {
  description = "Région AWS"
  type        = string
  default     = "eu-west-3"
}

variable "table_name" {
  description = "Nom de la table DynamoDB"
  type        = string
  default     = "gps-positions"
}
